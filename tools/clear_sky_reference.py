"""Step 1b of the owner decision of 2026-12-07: the +7.83 W m⁻² between CERES EBAF clear-sky OLR
and RRTMG on the NCEP monthly state. Each candidate is swapped in alone; diagnosis only.

    .rrtmg/bin/python -I tools/clear_sky_reference.py out/<run> --out <dir> [--procs 8] [--day-stride 3]

Columns: as `tools/radiation_attrib.py state` (monthly means of the run's snapshots of years 2 on,
every `--lon-stride`-th longitude of the run's Gaussian grid, every latitude, Gaussian area
weights), RRTMG longwave with climlab's APE ozone at the column's latitude. The base state `v0` is
the one of 2026-12-07: NCEP/NCAR R1 1991–2020 monthly T (1000–10 hPa) and q (1000–300 hPa), the
model's T and q outside those ranges, the model's T_s and p_s, CO2 400 ppm, climlab's APE gases.

Variants (each changes one thing against its parent):
- `gas` (v0): CO2, CH4, N2O, CFC-11, CFC-12, CCl4 at their 2001–2020 NOAA GML global means
  (reference/raw/gml_*; HCFC-22 not fetched, 0 as before).
- `qx` (gas): q handed to climlab as q/(1 − q) (climlab reads it as a mixing ratio).
- `r1rh_w`, `r1rh_i` (gas): R1 q rebuilt from R1 monthly RH, q = RH·q_sat(T, p), q_sat over water
  (Bolton 1980) or over ice below 0 °C (Murphy & Koop 2005 eq. 7): the error of building q from a
  monthly-mean RH, measured where R1 has both (1000–300 hPa); it chooses the rule for R2.
- `up` (gas): q above 300 hPa (to 100 hPa) from R2 instead of the model's.
- `r2_low` (gas): T and q from NCEP-DOE R2 over R1's ranges (T 1000–10, q 1000–300 hPa).
- `r2` (r2_low): R2 q also over 300–100 hPa.
- `skt` (gas): T_s from the R1 skin temperature instead of the model's.
- `daily`: R1 daily means of 2015 (T 1000–10 hPa, q 1000–300 hPa; every `--day-stride`-th day,
  the model's monthly T_s, p_s and upper-level q), the mean of the daily OLRs against the OLR of
  the month's mean column (same days): the monthly-mean bias in observed columns (synoptic part;
  the diurnal part is not resolved by daily means).
"""

import argparse
import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import radiation_attrib as ra  # noqa: E402

RAW = ra.ROOT / "reference" / "raw"


def gml_means(y0=2001, y1=2020):
    """2001–2020 global-mean volume mixing ratios from the NOAA GML files (fetch_reference.py)."""
    out = {}
    for k, f, s in [("CO2", "gml_co2/co2_annmean_gl.txt", 1e-6), ("CH4", "gml_ch4/ch4_annmean_gl.txt", 1e-9),
                    ("N2O", "gml_n2o/n2o_annmean_gl.txt", 1e-9)]:
        a = np.loadtxt(RAW / f, comments="#")
        sel = (a[:, 0] >= y0) & (a[:, 0] <= y1)
        out[k] = float(a[sel, 1].mean()) * s
    for k, f, c in [("CFC11", "gml_cfc11/HATS_global_F11.txt", "HATS_Global_F11"),
                    ("CFC12", "gml_cfc12/HATS_global_F12.txt", "HATS_Global_F12"),
                    ("CCL4", "gml_ccl4/HATS_global_CCl4.txt", "HATS_Global_CCl4")]:
        lines = [x for x in (RAW / f).read_text().splitlines() if x.strip() and not x.startswith("#")]
        i = lines[0].split().index(c)
        a = np.array([[float(v) for v in x.split()[:i + 1]] for x in lines[1:]])
        sel = (a[:, 0] >= y0) & (a[:, 0] <= y1) & np.isfinite(a[:, i])
        out[k] = float(a[sel, i].mean()) * 1e-12
    return out


def qsat(t, p_hpa, ice):
    """Saturation specific humidity [kg/kg]; water: Bolton (1980) eq. 10; ice below 273.15 K:
    Murphy & Koop (2005) eq. 7 (when `ice`)."""
    tc = t - 273.15
    es = 611.2 * np.exp(17.67 * tc / (tc + 243.5))
    if ice:
        ei = np.exp(9.550426 - 5723.265 / t + 3.53068 * np.log(t) - 0.00728332 * t)
        es = np.where(t < 273.15, ei, es)
    p = p_hpa * 100.0
    e = np.minimum(es, 0.5 * p)
    return 0.622 * e / (p - 0.378 * e)


def load(name, var, fname):
    import netCDF4
    with netCDF4.Dataset(RAW / name / fname) as d:
        v = d.variables[var]
        v.set_auto_maskandscale(True)
        x = np.ma.filled(v[:].astype(float), np.nan)
        lev = np.asarray(d.variables["level"][:], float) if "level" in d.variables else None
        return x, np.asarray(d.variables["lat"][:], float), np.asarray(d.variables["lon"][:], float), lev


def kelvin(x):
    return x + (273.15 if np.nanmean(x) < 100 else 0.0)


def kgkg(x):
    return x / 1000.0 if np.nanmean(x) > 0.1 else x


def model_monthly(run, lons, cache):
    if cache.exists():
        z = np.load(cache)
        return {k: z[k] for k in ("t", "q", "ps", "ts")}
    nl, nlat = len(run.half) - 1, len(run.lat)
    acc = {k: np.zeros((12, nl if k in "tq" else 1, nlat, len(lons))) for k in ("t", "q", "ps", "ts")}
    cnt = np.zeros(12)
    for s in run.steps:
        mo = int(((s * run.dt) % ra.YEAR) / (ra.YEAR / 12.0))
        for k in acc:
            x = run.f(k, s).astype(float)
            acc[k][mo] += (x[..., lons] if x.ndim == 3 else x[None, :, lons])
        cnt[mo] += 1
    for k in acc:
        acc[k] /= cnt[:, None, None, None]
    np.savez(cache, **acc)
    return acc


def nearest(la, lo, lat, lon):
    return int(np.argmin(np.abs(la - lat))), int(np.argmin(np.abs(((lo - lon + 180) % 360) - 180)))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("--out", required=True)
    ap.add_argument("--lon-stride", type=int, default=8)
    ap.add_argument("--procs", type=int, default=8)
    ap.add_argument("--day-stride", type=int, default=3)
    ap.add_argument("--skip-daily", action="store_true")
    a = ap.parse_args()
    run = ra.Run(a.run)
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    lons = list(range(0, len(run.lon), a.lon_stride))
    m = model_monthly(run, lons, out / "model_monthly.npz")
    gas = gml_means()
    print("2001-2020 gases:", {k: f"{v:.4g}" for k, v in gas.items()}, flush=True)

    t1, la1, lo1, lev_t1 = load("ncep_air_p", "air", "air.mon.ltm.1991-2020.nc")
    q1, _, _, lev_q1 = load("ncep_shum_p", "shum", "shum.mon.ltm.1991-2020.nc")
    rh1, _, _, lev_rh1 = load("ncep_rhum_p", "rhum", "rhum.mon.ltm.1991-2020.nc")
    t2, la2, lo2, lev_t2 = load("ncep2_air_p", "air", "air.mon.ltm.1991-2020.nc")
    rh2, _, _, lev_rh2 = load("ncep2_rhum_p", "rhum", "rhum.mon.ltm.1991-2020.nc")
    skt, las, los, _ = load("ncep_skt", "skt", "skt.sfc.mon.ltm.1991-2020.nc")
    t1, q1, t2, skt = kelvin(t1), kgkg(q1), kelvin(t2), kelvin(skt)
    assert np.allclose(la1, la2) and np.allclose(lo1, lo2)
    lev_rh2_100 = lev_rh2 >= 100.0

    variants = ["v0", "gas", "qx", "r1rh_w", "r1rh_i", "up", "r2_low", "r2", "skt"]
    cols = {v: [] for v in variants}
    lat, w, mon = [], [], []
    for mo in range(12):
        for j in range(len(run.lat)):
            for ii, i in enumerate(lons):
                jn, inn = nearest(la1, lo1, run.lat[j], run.lon[i])
                js, iss = nearest(las, los, run.lat[j], run.lon[i])
                ps = m["ps"][mo, 0, j, ii]
                ph = run.half * ps
                p = 0.5 * (ph[1:] + ph[:-1]) / 100.0
                tm, qm = m["t"][mo, :, j, ii], np.maximum(m["q"][mo, :, j, ii], 0.0)
                ts = m["ts"][mo, 0, j, ii]
                tn1 = ra.to_levels(t1[mo, :, jn, inn], lev_t1, p, tm)
                qn1 = np.maximum(ra.to_levels(q1[mo, :, jn, inn], lev_q1, p, qm), 0.0)
                # RH-based q on the pressure levels, then interpolated like q
                qrw = rh1[mo, :, jn, inn] / 100.0 * qsat(t1[mo, :len(lev_rh1), jn, inn], lev_rh1, False)
                qri = rh1[mo, :, jn, inn] / 100.0 * qsat(t1[mo, :len(lev_rh1), jn, inn], lev_rh1, True)
                q2l = rh2[mo, :, jn, inn] / 100.0 * qsat(t2[mo, :, jn, inn], lev_rh2, True)
                tn2 = ra.to_levels(t2[mo, :, jn, inn], lev_t2, p, tm)
                q2_300 = np.maximum(ra.to_levels(q2l[:len(lev_q1)], lev_q1, p, qm), 0.0)
                q2_100 = np.maximum(ra.to_levels(q2l[lev_rh2_100], lev_rh2[lev_rh2_100], p, qm), 0.0)
                up = np.where(p < 300.0, q2_100, qn1)  # R1 q below 300 hPa, R2 q 300-100 hPa
                base = {"ph": ph, "ts": ts, "lat": run.lat[j], "ozone": True}
                g = {**base, "gases": gas}
                cols["v0"].append({**base, "t": tn1, "q": qn1})
                cols["gas"].append({**g, "t": tn1, "q": qn1})
                cols["qx"].append({**g, "t": tn1, "q": qn1, "q_exact": True})
                cols["r1rh_w"].append({**g, "t": tn1, "q": np.maximum(ra.to_levels(qrw, lev_rh1, p, qm), 0.0)})
                cols["r1rh_i"].append({**g, "t": tn1, "q": np.maximum(ra.to_levels(qri, lev_rh1, p, qm), 0.0)})
                cols["up"].append({**g, "t": tn1, "q": up})
                cols["r2_low"].append({**g, "t": tn2, "q": q2_300})
                cols["r2"].append({**g, "t": tn2, "q": q2_100})
                cols["skt"].append({**g, "ts": float(skt[mo, js, iss]), "t": tn1, "q": qn1})
                lat.append(run.lat[j])
                w.append(run.w[j])
                mon.append(mo)
    lat, w = np.array(lat), np.array(w)
    res = {}
    for v in variants:
        r = np.array(ra._pool_map(ra.rrtmg_lw, cols[v], a.procs))
        res[v] = r[:, 0]
        print(f"{v}: OLR {ra.band_stats(res[v], lat, w)['global']:.2f}", flush=True)

    daily = None
    if not a.skip_daily:
        daily = cmd_daily(run, m, lons, gas, a)
    ceres = float(json.loads((ra.ROOT / "out/lwrefit/attrib/state_summary.json").read_text())["ceres_clear_olr"])
    parents = {"gas": "v0", "qx": "gas", "r1rh_w": "gas", "r1rh_i": "gas", "up": "gas", "r2_low": "gas",
               "r2": "r2_low", "skt": "gas"}
    summ = {"run": str(run.path), "columns": len(lat), "gases_2001_2020": gas, "ceres_clr_t": ceres,
            "olr": {v: ra.band_stats(res[v], lat, w) for v in variants},
            "delta": {v: ra.band_stats(res[v] - res[p], lat, w) for v, p in parents.items()},
            "daily": daily}
    np.savez(out / "reference_columns.npz", lat=lat, w=w, month=np.array(mon), **{f"olr_{v}": x for v, x in res.items()})
    (out / "reference_summary.json").write_text(json.dumps(summ, indent=1))
    lines = [f"CERES EBAF Ed4.1 clr_t 2001-2020: {ceres:.2f}",
             "| variant | parent | global OLR | Δ vs parent | " + " | ".join(n for n, _, _ in ra.BANDS) + " |",
             "|---|---|---|---|" + "---|" * len(ra.BANDS)]
    for v in variants:
        d = summ["delta"].get(v)
        lines.append(f"| {v} | {parents.get(v, '')} | {summ['olr'][v]['global']:.2f} | "
                     + (f"{d['global']:+.2f} | " + " | ".join(f"{d[n]['contrib']:+.2f}" for n, _, _ in ra.BANDS)
                        if d else " | " + " | ".join("" for _ in ra.BANDS)) + " |")
    if daily:
        lines.append(f"daily 2015 (R1, every {a.day_stride}th day): mean of daily OLR − OLR of monthly-mean column: "
                     f"{daily['global']:+.2f} (" + ", ".join(f"{n} {daily[n]['contrib']:+.2f}" for n, _, _ in ra.BANDS) + ")")
    (out / "reference.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


def cmd_daily(run, m, lons, gas, a):
    import netCDF4
    with netCDF4.Dataset(RAW / "ncep_daily_air_2015/air.2015.nc") as d:
        td = np.ma.filled(d["air"][:].astype(float), np.nan)
        la, lo, lev_t = (np.asarray(d[k][:], float) for k in ("lat", "lon", "level"))
    with netCDF4.Dataset(RAW / "ncep_daily_p/shum.2015.nc") as d:
        qd = np.ma.filled(d["shum"][:].astype(float), np.nan)
        lev_q = np.asarray(d["level"][:], float)
    td, qd = kelvin(td), kgkg(qd)
    days = np.arange(0, 365, a.day_stride)
    month_of = (np.datetime64("2015-01-01") + days.astype("timedelta64[D]")).astype("datetime64[M]").astype(int) % 12
    cols, groups = [], []  # groups: (lat, n_days) per (column, month), the month-mean column last
    for j in range(len(run.lat)):
        for ii, i in enumerate(lons):
            jn, inn = nearest(la, lo, run.lat[j], run.lon[i])
            for mo in range(12):
                ps = m["ps"][mo, 0, j, ii]
                ph = run.half * ps
                p = 0.5 * (ph[1:] + ph[:-1]) / 100.0
                tm, qm = m["t"][mo, :, j, ii], np.maximum(m["q"][mo, :, j, ii], 0.0)
                sel = days[month_of == mo]
                ts_, qs_ = [], []
                for dd in sel:
                    ts_.append(ra.to_levels(td[dd, :, jn, inn], lev_t, p, tm))
                    qs_.append(np.maximum(ra.to_levels(qd[dd, :, jn, inn], lev_q, p, qm), 0.0))
                base = {"ph": ph, "ts": m["ts"][mo, 0, j, ii], "lat": run.lat[j], "ozone": True, "gases": gas}
                for t_, q_ in zip(ts_, qs_):
                    cols.append({**base, "t": t_, "q": q_})
                cols.append({**base, "t": np.mean(ts_, axis=0), "q": np.mean(qs_, axis=0)})
                groups.append((j, len(ts_)))
    print(f"daily: {len(cols)} columns ({len(days)} days)", flush=True)
    r = np.array(ra._pool_map(ra.rrtmg_lw, cols, a.procs))[:, 0]
    diff, lat, w, k = [], [], [], 0
    for j, n in groups:
        diff.append(r[k:k + n].mean() - r[k + n])
        k += n + 1
        lat.append(run.lat[j])
        w.append(run.w[j])
    st = ra.band_stats(np.array(diff), np.array(lat), np.array(w))
    print(f"daily: mean(daily OLR) − OLR(monthly mean) {st['global']:+.3f}", flush=True)
    return st


if __name__ == "__main__":
    main()
