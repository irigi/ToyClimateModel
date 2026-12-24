#!/usr/bin/env python3
"""Why the model's air over the sea is too dry: reading A, profiles over the ice-free sea (docs/plans/sea-air-dryness.md,
frozen at 663cf8a). Saved output only.

    .venv/bin/python -I tools/sea_air.py ten K N    # 10 m state of the budget year from its hourly stream, part K of N
    .venv/bin/python -I tools/sea_air.py years      # 5-daily profiles of the gate's years 2-6 and of its viewer year
    .venv/bin/python -I tools/sea_air.py igra       # climatology 1991-2020 of the island soundings
    .venv/bin/python -I tools/sea_air.py verdict    # tables and verdicts of the plan -> out/sea-air/verdict.{txt,json}
    .venv/bin/python -I tools/sea_air.py figure     # docs/figures/sea_air_profiles.png

Needs out/sea-air/era5_monthly.npz (tools/era5_sea_air.py). d = model - reference, g/kg, year means over cells and months
without land and with sea ice < 0.01. How the plan's words are put into numbers, written before any result:
- e(level) = max(|reference - soundings|, mean over the region's islands of the year means; half the range of the gate's
  years 2-6). 10 m: 0.2 g/kg. e belongs to the reference used (ERA5 or NCEP R1).
- S: integrals of d over pressure, in every cell: surface (10 m value), 1000 (where allowed), 925 | 925, 850, 700, 600 hPa.
- Temperature's share of the low deficit: d_T = RH_ref (q_s(T_model) - q_s(T_ref)) integrated as d over the low layer.
- V = E / (rho (q10 - q850)); reference q10 from NOCS, q850 from ERA5, E from NOCS or from ERA5. "Too large": above the
  largest reference V, with q10 - q850 of the reference made smaller by sqrt(e10^2 + e850^2).
- Carried up through a half level by a process = what it takes out of the layers below: surface evaporation minus the
  change by the boundary-layer scheme; minus the change by convection; minus the change by centred vertical advection;
  minus the numerical remainder (transport - centred horizontal - centred vertical). Shares among the positive ones.
  Condensation and horizontal advection below are printed beside, they lift nothing.
- Descent: mean omega at 700 hPa over the cells that sink in the respective data set.
"""
import collections
import glob
import json
import os
import pathlib
import sys
import zipfile

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")
import numpy as np  # noqa: E402

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import surface_heat_split as shs  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "out/sea-air"
MAIN = pathlib.Path("/home/blue-whale/Projects/ToyClimateModel")
YEAR = pathlib.Path("/home/blue-whale/Projects/tcm-wt-maps/out/q141/year")
NOCS = pathlib.Path("/home/blue-whale/Projects/tcm-wt-veg/out/surface-heat/nocs_t42.npz")
shs.RUNS["q141"] = (str(YEAR), 2191.5, 2556.75)
G, RD, LV = shs.G, shs.RD, shs.LV
LEV = np.array([1000.0, 925, 850, 700, 600, 500])
REG = [("deep tropics 10S-10N", -10, 10), ("trades 10-25N", 10, 25), ("trades 25-10S", -25, -10),
       ("storm track 40-60N", 40, 60), ("storm track 60-40S", -60, -40)]
BESIDE = [("25-40N", 25, 40), ("40-25S", -40, -25)]
E10 = 0.2
SEASON = {"year": range(12), "DJF": (11, 0, 1), "JJA": (5, 6, 7)}


def clim(name):
    return np.load(YEAR / f"climatology/monthly_{name}.npy").astype(float)


def grid():
    lat, lon = shs.latlon("q141")
    return lat, lon, shs.weights("q141")


def sea_mask():
    return shs.classes("q141")["sea"]


def to_levels(x, ps, sigma):
    """[lev, ...] on sigma, ps [Pa] -> LEV, linear in ln p; nan below the lowest full level."""
    lp = np.log(sigma[:, None] * ps.ravel()[None])
    f = x.reshape(len(sigma), -1)
    out = np.full((len(LEV), f.shape[1]), np.nan)
    c = np.arange(f.shape[1])
    for i, p in enumerate(np.log(LEV * 100)):
        k = np.clip((lp < p).sum(0), 1, len(sigma) - 1)
        w = (p - lp[k - 1, c]) / (lp[k, c] - lp[k - 1, c])
        out[i] = np.where(w <= 1 + 1e-9, f[k - 1, c] * (1 - w) + f[k, c] * w, np.nan)
    return out.reshape((len(LEV),) + ps.shape)


def nearest(x, la, lo):
    """[..., la, lo] sampled at the nearest point of the model grid."""
    lat, lon, _ = grid()
    j = np.abs(np.asarray(la)[None] - lat[:, None]).argmin(1)
    i = np.abs((np.asarray(lo)[None] - lon[:, None] + 180) % 360 - 180).argmin(1)
    return x[..., j, :][..., i]


# ---- preparation --------------------------------------------------------------------------------------------------------
def ten(k, n):
    """Monthly means of the 10 m state of the budget year, as surface_heat_split.sea for the gate."""
    t0, t1 = shs.RUNS["q141"][1:]
    sel = np.arange(0, shs.n_records("q141"), 5)[k::n]
    sea, orog = sea_mask(), shs.static("q141", "orog")
    acc, cnt = np.zeros((4, 12, 64, 128)), np.zeros((12, 64, 128))
    for part in np.array_split(sel, max(1, len(sel) // 40)):
        tas, days = shs.weather("q141", "tas", part)
        ok = (days > t0) & (days <= t1)
        if not ok.any():
            continue
        part, tas, days = part[ok], tas[ok], days[ok]
        huss, u, v, psl = (shs.weather("q141", x, part)[0] for x in ("huss", "uas", "vas", "psl"))
        sst = shs.sst_at("q141", days)
        mon = np.minimum(((days / 365.25) % 1 * 12).astype(int), 11)
        m = sea[mon]
        ix = np.nonzero(m)
        ts, ta, q, w = sst[m], tas[m], huss[m], np.hypot(u, v)[m]
        ps = psl[m] * np.exp(-G * orog[ix[1], ix[2]] / (RD * ta))
        s = shs.model_law(ts, ta, q, w, ps)
        t10, q10, _ = shs.model_profile(s, ts, shs.SALT * shs.qsat(ts, ps), 10.0)
        flat = np.ravel_multi_index((mon[ix[0]], ix[1], ix[2]), cnt.shape)
        good = np.isfinite(t10) & np.isfinite(q10) & np.isfinite(s["ql"]) & np.isfinite(s["le"])
        cnt += np.bincount(flat[good], minlength=cnt.size).reshape(cnt.shape)
        for i, x in enumerate((t10, q10, s["ql"], s["le"])):
            acc[i] += np.bincount(flat[good], x[good], minlength=cnt.size).reshape(cnt.shape)
    np.savez(OUT / f"ten_{k}of{n}.npz", acc=acc, cnt=cnt)


def ten_load():
    fs = sorted(OUT.glob("ten_*of*.npz"))
    assert fs and len(fs) == int(fs[0].stem.split("of")[1])
    d = [np.load(f) for f in fs]
    cnt = sum(x["cnt"] for x in d)
    with np.errstate(all="ignore"):
        return dict(zip(("t10", "q10", "ql", "le"), sum(x["acc"] for x in d) / cnt))


def years():
    """Region means of q [g/kg] at LEV from the 5-daily snapshots: years 2-6 of the gate and its viewer year (7)."""
    lat, _, wt = grid()
    sea = sea_mask()
    sigma = np.array(json.load(open(YEAR / "meta.json"))["sigma"])
    res = {}
    for run, lo, hi in (("t42_gate_x81", 2, 6), ("gate_view", 7, 7)):
        d = MAIN / "out/q56" / run / "fields"
        assert np.allclose(json.load(open(d.parent / "meta.json"))["sigma"], sigma)
        acc = collections.defaultdict(lambda: [0.0, 0.0])
        for f in sorted(d.glob("q_*.npy")):
            step = int(f.stem[2:])
            y = int((step - 1) // 35064) + 1
            if not lo <= y <= hi:
                continue
            mon = int(((step - 1) % 35064) / 2922)
            q = to_levels(np.load(f).astype(float), np.load(d / f"ps_{step:06d}.npy").astype(float), sigma)
            for nm, a, b in REG + BESIDE:
                w = wt * sea[mon] * ((lat >= a) & (lat < b))[:, None]
                ok = np.isfinite(q)
                acc[f"{y}|{nm}"][0] += (np.where(ok, q, 0) * w).sum((1, 2))
                acc[f"{y}|{nm}"][1] += (ok * w).sum((1, 2))
        for k, (s, c) in acc.items():
            res[k] = (1e3 * s / c).tolist()
    json.dump(res, open(OUT / "years.json", "w"), indent=1)


def igra():
    """Monthly climatology of q, T at LEV (600 hPa missing) and at the surface of the usable islands.

    The archive's format note calls the vapour pressure "Pascal"; the numbers are tenths of a pascal: 34581 beside 30.2 C.
    Read so, all values of these islands lie between 2 and 101 % relative humidity, at every station and in every year.
    """
    lat, lon, _ = grid()
    land = shs.static("q141", "land")
    ref = OUT / "ref/igra"
    st = {}
    for ln in open(ref / "igra2-station-list.txt"):
        try:
            a, o, e = float(ln[12:20]), float(ln[21:30]), float(ln[31:37])
        except ValueError:
            continue
        j, i = np.abs(lat - a).argmin(), np.abs((lon - o + 180) % 360 - 180).argmin()
        if abs(a) <= 60 and -900 < e <= 100 and land[j, i] == 0:
            st[ln[:11]] = (a, o, ln[41:71].strip(), int(j), int(i))
    val = {v: collections.defaultdict(list) for v in ("vapr", "temp")}
    for v in val:
        for h in ("00", "12"):
            z = zipfile.ZipFile(ref / f"{v}_{h}z-mly.txt.zip")
            for ln in z.open(z.namelist()[0]):
                ln = ln.decode()
                if ln[:11] in st and 1991 <= int(ln[12:16]) <= 2020:
                    p = int(ln[20:24])
                    if p == 9999 or p in LEV:
                        val[v][ln[:11], p, int(ln[17:19]) - 1].append((int(ln[12:16]), float(ln[25:31])))
    out = {}
    for s, (a, o, nm, j, i) in st.items():
        n = [len({(y, m) for m in range(12) for y, _ in val["vapr"].get((s, p, m), [])}) for p in (925, 850, 700)]
        if min(n) < 60:  # the count of the plan: at least 60 months at 925, 850 and 700 hPa
            continue
        r = {"name": nm, "lat": a, "lon": o, "j": j, "i": i, "months": min(n), "q": {}, "t": {}}
        for p in [9999] + [int(x) for x in LEV]:
            e = [val["vapr"].get((s, p, m)) for m in range(12)]
            t = [val["temp"].get((s, p, m)) for m in range(12)]
            if all(e) and all(t):
                e = np.array([np.mean([x for _, x in y]) for y in e]) / 10  # tenths of Pa
                pp = 101000.0 if p == 9999 else p * 100.0
                r["q"][p] = (1e3 * 0.622 * e / (pp - 0.378 * e)).tolist()
                r["t"][p] = [np.mean([x for _, x in y]) / 10 + 273.15 for y in t]
                rh = np.array(r["q"][p]) / 1e3 / shs.qsat(np.array(r["t"][p]), pp)
                assert rh.max() < 1.05 and (p < 9999 or rh.min() > 0.3), (s, p, rh)  # catches a wrong unit
        out[s] = r
    json.dump(out, open(OUT / "igra.json", "w"), indent=1)
    print(len(out), "islands")


# ---- reading ------------------------------------------------------------------------------------------------------------
def references():
    """{name: q [g/kg], t [K], w, ps, le on [month, LEV, 64, 128]} for ERA5 and NCEP R1."""
    import netCDF4

    e = np.load(OUT / "era5_monthly.npz")
    k = [int(np.where(e["level"] == p)[0][0]) for p in LEV]
    n = lambda x: nearest(x, e["lat"], e["lon"]).astype(float)  # noqa: E731
    r = {"ERA5": {"q": 1e3 * n(e["q"][:, k]), "t": n(e["t"][:, k]), "w": n(e["w"][:, k]), "ps": n(e["sp"]), "lhf": n(e["lhf"])}}
    raw = MAIN / "reference/raw"
    o = {}
    for key, d, v in (("q", "ncep_shum_p/shum", "shum"), ("t", "ncep_air_p/air", "air")):
        f = netCDF4.Dataset(f"{raw / d}.mon.ltm.1991-2020.nc")
        kk = [int(np.where(np.isclose(f["level"][:], p))[0][0]) for p in LEV]
        o[key] = nearest(np.ma.filled(f[v][:].astype(float), np.nan)[:, kk], f["lat"][:], f["lon"][:])
    o["t"] = o["t"] + 273.15
    f = netCDF4.Dataset(raw / "ncep_rhum/rhum.sig995.mon.ltm.1991-2020.nc")
    o["rh40"] = nearest(np.ma.filled(f["rhum"][:].astype(float), np.nan), f["lat"][:], f["lon"][:]) / 100
    o["ps"] = r["ERA5"]["ps"]
    r["NCEP"] = o
    return r


def low_and_mid(d10, d, ps, use1000):
    """Integrals [kg m-2] of d (g/kg) from the surface to 925 and from 925 to 600 hPa, per cell and month."""
    a = np.where(use1000, (d10 + np.nan_to_num(d[:, 0])) / 2 * (ps - 1e5) + (np.nan_to_num(d[:, 0]) + d[:, 1]) / 2 * 7500, (d10 + d[:, 1]) / 2 * (ps - 92500))
    b = (d[:, 1] + d[:, 2]) / 2 * 7500 + (d[:, 2] + d[:, 3]) / 2 * 15000 + (d[:, 3] + d[:, 4]) / 2 * 10000
    return a / G / 1e3, b / G / 1e3


def budget():
    """Vapour taken out from below two half levels by process [kg m-2 s-1] on [month, half, 64, 128]."""
    ps, evap, out = clim("ps"), None, None
    names = ["evaporation", "mixing", "convection", "vertical advection", "numerical remainder", "horizontal advection", "condensation", "other"]
    ds = sorted((YEAR / "climatology").glob("budget_*"))
    assert len(ds) == 12
    out = np.zeros((len(names), 12, 2, 64, 128))
    for d in ds:
        m = json.load(open(d / "month.json"))["month"]
        j = json.load(open(d / "vapour_budget.json"))
        sh = np.array(j["sigma_half"])
        x, T = np.load(d / "vapour_terms.npy").astype(float), j["terms"]
        ah, av = (np.load(d / f"vapour_advection_{c}.npy").astype(float) for c in "hv")
        t = lambda *n: sum(x[i] for i, y in enumerate(T) if y in n)  # noqa: E731
        bl, tr = t("kprofile_boundary_layer"), t("sl_advection")
        parts = [None, None, t("simplified_betts_miller"), av, tr - ah - av, ah, t("large_scale_condensation")]
        parts.append(x.sum(0) - bl - tr - parts[2] - parts[6])
        dm = np.diff(sh)[:, None, None] * ps[m][None] / G
        e = (bl * dm).sum(0)
        for h, s in enumerate((0.90330029, 0.83102123)):
            k = int(np.abs(sh - s).argmin())
            assert abs(sh[k] - s) < 1e-6
            out[0, m, h] = e
            out[1, m, h] = e - (bl * dm)[k:].sum(0)
            for i in range(2, 8):
                out[i, m, h] = -(parts[i] * dm)[k:].sum(0)
    return names, out


def verdict():
    lat, _, wt = grid()
    sea, ps = sea_mask(), clim("ps")
    sigma = np.array(json.load(open(YEAR / "meta.json"))["sigma"])
    P = lambda n: np.stack([to_levels(clim(n)[m], ps[m], sigma) for m in range(12)])  # noqa: E731
    mod = {"q": 1e3 * P("q"), "t": P("t"), "w": P("omega")}
    T10 = ten_load()
    noc = dict(np.load(NOCS))
    ref, yr, isl = references(), json.load(open(OUT / "years.json")), json.load(open(OUT / "igra.json"))
    names, bud = budget()
    base = sea & np.isfinite(T10["q10"]) & np.isfinite(noc["qair"]) & np.isfinite(noc["at"]) & np.isfinite(noc["lhf"])
    evap = clim("evap")
    lines, res = [], {}

    def say(s=""):
        lines.append(s)
        print(s)

    def region(a, b, months):
        m = np.zeros(12, bool)
        m[list(months)] = True
        return wt[None] * base * ((lat >= a) & (lat < b))[None, :, None] * m[:, None, None]

    def avg(x, w):
        ok = np.isfinite(x)
        return float((np.where(ok, x, 0) * w).sum() / (ok * w).sum()) if (ok * w).sum() else float("nan")

    say("cells and months of the sea with NOCS data: %.3f of the sea's 60S-60N area" % ((wt[None] * base * (abs(lat) < 60)[None, :, None]).sum() / (wt[None] * sea * (abs(lat) < 60)[None, :, None]).sum()))
    d10 = 1e3 * T10["q10"] - noc["qair"]
    for season, months in SEASON.items():
        for nm, a, b in REG + (BESIDE if season == "year" else []):
            w = region(a, b, months)
            r = res.setdefault(f"{season}|{nm}", {"area": float(w.sum() / wt.sum() / len(months))})
            st = [s for s in isl.values() if a <= s["lat"] < b]
            for rn, R in ref.items():
                use = (ps >= 1.005e5) & (R["ps"] >= 1.005e5)
                d = mod["q"] - R["q"]
                use &= np.isfinite(d[:, 0])  # else straight from 10 m to 925 hPa
                D = d.copy()
                D[:, 0] = np.where(use, D[:, 0], np.nan)
                dq = [avg(d10, w)] + [avg(D[:, i], w) for i in range(6)]
                e, bias = [E10], []
                for i, p in enumerate(LEV):
                    x = [np.mean([R["q"][m, i, s["j"], s["i"]] - s["q"][str(int(p))][m] for m in months]) for s in st if str(int(p)) in s["q"]]
                    y = [yr[f"{k}|{nm}"][i] for k in range(2, 7)]
                    bias.append(float(np.mean(x)) if x else float("nan"))
                    e.append(float(np.nanmax([abs(bias[-1]), (max(y) - min(y)) / 2])))
                lo, mid = low_and_mid(d10, d, ps, use)
                lo, mid = avg(lo, w), avg(mid, w)
                S = -mid / lo if lo else float("nan")
                sgn = [int(x > ee) - int(x < -ee) for x, ee in zip(dq, e)]
                dry, moist = [s < 0 for s in sgn], [s > 0 for s in sgn]
                if dry[0] and (dry[1] or dry[2]) and (moist[3] or moist[4]) and S >= 0.5:
                    v = "LIFTED"
                elif dry[0] and dry[2] and dry[3] and dry[4]:
                    v = "DRY THROUGHOUT"
                elif dry[0] and not any(sgn[2:5]):
                    v = "ONLY AT THE BOTTOM"
                else:
                    v = "UNDECIDED"
                # temperature's share of the low deficit
                rh10 = noc["qair"] / 1e3 / shs.qsat(noc["at"] + 273.15, ps)
                dT10 = 1e3 * rh10 * (shs.qsat(T10["t10"], ps) - shs.qsat(noc["at"] + 273.15, ps))
                pl = LEV[None, :, None, None] * 100
                qsr = shs.qsat(R["t"], pl)
                dTl = 1e3 * (R["q"] / 1e3 / qsr) * (shs.qsat(mod["t"], pl) - qsr)
                share = avg(low_and_mid(dT10, dTl, ps, use)[0], w) / lo
                dt = [avg(T10["t10"] - noc["at"] - 273.15, w)] + [avg(np.where(use, (mod["t"] - R["t"])[:, i], np.nan) if i == 0 else (mod["t"] - R["t"])[:, i], w) for i in range(6)]
                r[rn] = dict(d=dq, e=e, dT=dt, ref_minus_soundings=bias, islands=len(st), low=lo, mid=mid, S=S, verdict=v, share_T=share,
                             q_model=[avg(1e3 * T10["q10"], w)] + [avg(mod["q"][:, i], w) for i in range(6)],
                             share1000=float((w * use).sum() / w.sum()))
                say(f"\n{season} | {nm} | area {r['area']:.3f} | {rn} | {v} | low {lo:+.2f}, 925-600 {mid:+.2f} kg/m2, S {S:.2f}, temperature's share {share:+.2f}, islands {len(st)}")
                say("   level        " + "".join(f"{x:>8}" for x in ["10 m"] + [f"{p:.0f}" for p in LEV]))
                for lab, x in (("model q", r[rn]["q_model"]), ("d q g/kg", dq), ("e", e), ("ref - sound.", [float('nan')] + bias), ("d T K", dt)):
                    say(f"   {lab:13s}" + "".join(f"{y:8.2f}" for y in x))
            v1, v2 = r["ERA5"]["verdict"], r["NCEP"]["verdict"]
            r["verdict"] = v1 if v1 == v2 else "UNDECIDED (references disagree)"
            # cause: ventilation speed
            rho = ps / (RD * T10["t10"] * (1 + 0.608 * T10["q10"]))
            q850 = ref["ERA5"]["q"][:, 2]
            Vm = avg(evap, w) / avg(rho, w) / (avg(T10["q10"], w) - avg(mod["q"][:, 2], w) / 1e3)
            dqr, er = avg(noc["qair"], w) - avg(q850, w), np.hypot(E10, r["ERA5"]["e"][3])
            El = {"NOCS": avg(noc["lhf"], w), "ERA5": abs(avg(ref["ERA5"]["lhf"], w))}
            Vr = {k: x / LV / avg(rho, w) / dqr * 1e3 for k, x in El.items()}
            Vx = max(Vr.values()) * dqr / (dqr - er)
            r["V"] = dict(model=Vm, **Vr, upper=Vx, too_large=bool(Vm > Vx), E_model=LV * avg(evap, w), E=El)
            r["verdict_V"] = "too large" if Vm > Vx else "not shown too large"
            f = [[avg(bud[i][:, h], w) * 1e6 for i in range(len(names))] for h in (0, 1)]
            r["carriers"] = {}
            for h, s in enumerate(("0.903", "0.831")):
                up = {n: x for n, x in zip(names[1:5], f[h][1:5])}
                tot = sum(x for x in up.values() if x > 0)
                sh = {n: max(x, 0) / tot for n, x in up.items()}
                r["carriers"][s] = dict(flux=dict(zip(names, f[h])), share=sh, named=next((n for n, x in sh.items() if x >= 2 / 3), "several"))
            sink = {}
            for key, W in (("model", mod["w"]), ("ERA5", ref["ERA5"]["w"])):
                for i in (2, 3):
                    dn = w * (W[:, i] > 0)
                    sink[f"{key} {LEV[i]:.0f}"] = dict(descent=avg(W[:, i], dn), share=float(dn.sum() / w.sum()), mean=avg(W[:, i], w))
            r["omega"] = sink
            r["descent_ratio"] = sink["model 700"]["descent"] / sink["ERA5 700"]["descent"]
            r["d_sinking"] = {("sinking" if s > 0 else "rising"): [avg(d10, w * (s * ref["ERA5"]["w"][:, 3] > 0))] + [avg((mod["q"] - ref["ERA5"]["q"])[:, i], w * (s * ref["ERA5"]["w"][:, 3] > 0)) for i in range(1, 6)] for s in (1, -1)}
            r["pblh"] = avg(clim("pblh"), w)
            # near the surface, beside
            r["rh_lowest"] = avg(T10["ql"] / shs.qsat(np.load(YEAR / "climatology/monthly_t.npy")[:, -1].astype(float), ps * sigma[-1]), w)
            r["rh_ncep_40m"] = avg(ref["NCEP"]["rh40"], w)
            x = [np.mean([1e3 * T10["q10"][m, s["j"], s["i"]] - s["q"]["9999"][m] for m in months]) for s in st if "9999" in s["q"]]
            y = [np.mean([noc["qair"][m, s["j"], s["i"]] - s["q"]["9999"][m] for m in months]) for s in st if "9999" in s["q"]]
            r["islands_10m"] = dict(model_minus_sounding=float(np.nanmean(x)) if x else None, nocs_minus_sounding=float(np.nanmean(y)) if y else None)
            say(f"   => {r['verdict']}; V {1e3*Vm:.2f} mm/s, NOCS {1e3*Vr['NOCS']:.2f}, ERA5 {1e3*Vr['ERA5']:.2f}, limit {1e3*Vx:.2f}: {r['verdict_V']}; LE model {r['V']['E_model']:.1f}, NOCS {El['NOCS']:.1f}, ERA5 {El['ERA5']:.1f}")
            for s, c in r["carriers"].items():
                say(f"      sigma {s} [1e-6 kg/m2/s]: " + ", ".join(f"{n} {x:.1f}" for n, x in c["flux"].items()) + f" -> {c['named']} " + "/".join(f"{x:.2f}" for x in c["share"].values()))
            say("      omega Pa/s: " + ", ".join(f"{k} descent {x['descent']:.4f} (share {x['share']:.2f}, mean {x['mean']:+.4f})" for k, x in sink.items()) + f"; ratio 700 {r['descent_ratio']:.2f}")
            say(f"      d q against ERA5 in cells sinking / rising in ERA5 (10 m, 925..500): {np.round(r['d_sinking']['sinking'], 2).tolist()} / {np.round(r['d_sinking']['rising'], 2).tolist()}")
            say(f"      mixing depth {r['pblh']:.0f} m; RH lowest level {r['rh_lowest']:.3f}, NCEP 40 m {r['rh_ncep_40m']:.3f}; islands, surface: model - sounding {r['islands_10m']['model_minus_sounding']}, NOCS - sounding {r['islands_10m']['nocs_minus_sounding']}")
            if season == "year":
                y7 = yr[f"7|{nm}"]
                say("      check, budget year minus viewer year (snapshots) at LEV: " + " ".join(f"{r['ERA5']['q_model'][i+1]-y7[i]:+.2f}" for i in range(6)))
    tot = sum(res[f"year|{n}"]["area"] for n, _, _ in REG)
    by = collections.Counter()
    for n, _, _ in REG:
        by[res[f"year|{n}"]["verdict"]] += res[f"year|{n}"]["area"] / tot
    say("\nWhole sea, share of the five regions' area: " + ", ".join(f"{k} {x:.2f}" for k, x in by.items()))
    (OUT / "verdict.txt").write_text("\n".join(lines) + "\n")
    json.dump(res, open(OUT / "verdict.json", "w"), indent=1)


def figure():
    """Top: model minus each reference by height, with e of the reference. Bottom: BOMEX, q and vapour flux by height."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    import bomex_read as bx

    blue, orange, aqua, ink, grey = "#257de0", "#f47230", "#00b894", "#191919", "#666666"
    plt.rcParams.update({"font.size": 9, "axes.edgecolor": grey, "text.color": ink, "axes.labelcolor": ink, "xtick.color": grey, "ytick.color": grey,
                         "axes.spines.top": False, "axes.spines.right": False})
    res = json.load(open(OUT / "verdict.json"))
    f = plt.figure(figsize=(13, 9.2))
    top = f.add_gridspec(1, 5, top=0.88, bottom=0.55, left=0.06, right=0.985, wspace=0.12)
    y = [1020] + LEV.tolist()
    for i, (n, _, _) in enumerate(REG):
        ax = f.add_subplot(top[i])
        r = res[f"year|{n}"]
        for rn, c, dy in (("ERA5", blue, -7), ("NCEP", orange, 7)):
            d, e = np.array(r[rn]["d"]), np.array(r[rn]["e"])
            yy = np.array(y) + dy
            ax.plot(d[1:], yy[1:], color=c, lw=2, marker="o", ms=5, label=f"model minus {rn}")
            ax.errorbar(d[1:], yy[1:], xerr=e[1:], fmt="none", ecolor=c, elinewidth=1, capsize=2, alpha=0.7)
        ax.errorbar(r["ERA5"]["d"][0], 1032, xerr=E10, fmt="D", color=ink, ms=6, elinewidth=1, capsize=2, label="model minus NOCS ship data, 10 m")
        ax.axvline(0, color=grey, lw=0.8)
        ax.set(xlim=(-2.9, 4.1), ylim=(1050, 480), title=f"{n}\n{r['verdict'].lower()}", xlabel="g/kg")
        ax.title.set_fontsize(9.5)
        ax.set_yticks(LEV)
        ax.set_yticklabels([f"{p:.0f}" for p in LEV] if i == 0 else [])
        if i == 0:
            ax.set_ylabel("pressure [hPa]")
            h = ax.get_legend_handles_labels()
    f.text(0.06, 0.965, "Specific humidity over the ice-free sea, year mean: model minus reference; bars: error e of the reference", fontsize=11)
    f.legend(*h, loc="upper left", bbox_to_anchor=(0.055, 0.96), ncol=3, frameon=False)
    L, z = bx.les(), np.arange(20, 2900, 20.0)
    bot = f.add_gridspec(1, 2, top=0.43, bottom=0.06, left=0.06, right=0.985, wspace=0.14)
    a1, a2 = f.add_subplot(bot[0]), f.add_subplot(bot[1])
    Q = np.array([np.interp(z, m["z"], m["q"]) for m in L.values()])
    F = np.array([np.interp(z, m["zb"], m["flux"]) for m in L.values()])
    for ax, x in ((a1, Q), (a2, F)):
        ax.fill_betweenx(z, x.min(0), x.max(0), color="#d9d9d9", lw=0, label="11 large-eddy models, lowest to highest")
        ax.plot(x.mean(0), z, color=grey, lw=1.2, label="their mean")
    for run, c, lab, mk in (("B1", blue, "column, 26 levels (judged)", "o"), ("B3", orange, "column, 100 m layers", None), ("B2", aqua, "column, own surface fluxes", "s")):
        t = bx.load(run)[4:7]
        o = t[2]["z_mid"] < 3300
        a1.plot((1e3 * (bx.load(run)[5]["q"] + t[2]["q"]) / 2)[o], t[2]["z_mid"][o], color=c, lw=2, marker=mk, ms=6, label=lab)
        o = t[2]["z_low"] < 2700
        rho = np.interp(t[2]["z_low"][::-1], t[2]["z_mid"][::-1], (t[2]["p"] / (RD * t[2]["theta"] * (t[2]["p"] / 1e5) ** 0.2857))[::-1])[::-1]
        x = t["flux"].mean(0) / rho * 1e5
        x[-1] = t["evap"][:, 0].mean() / rho[-1] * 1e5
        a2.plot(x[o], t[2]["z_low"][o], color=c, lw=2, marker=mk, ms=6, label=lab)
    a1.set(xlim=(2.5, 18), ylim=(0, 2900), ylabel="height [m]", xlabel="specific humidity, hour 5 to 6 [g/kg]")
    a2.set(xlim=(-0.2, 7.2), ylim=(0, 2900), xlabel="upward vapour flux, hours 3 to 6 [$10^{-5}$ m/s]")
    a1.legend(frameon=False, loc="upper right")
    f.text(0.06, 0.45, "Trade-wind case BOMEX, one column: verdict of the judged run: " + json.load(open(OUT / "bomex/bomex.json"))["B1"]["verdict"].lower(), fontsize=11)
    f.savefig(ROOT / "docs/figures/sea_air_profiles.png", dpi=110)


def main():
    a = sys.argv[1:]
    if a[0] == "ten":
        ten(int(a[1]), int(a[2]))
    else:
        {"years": years, "igra": igra, "verdict": verdict, "figure": figure}[a[0]]()


if __name__ == "__main__":
    main()
