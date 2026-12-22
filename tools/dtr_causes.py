#!/usr/bin/env python3
"""The model's near-surface diurnal temperature range (DTR) against the processes of Lindvall & Svensson (Clim. Dyn.,
doi 10.1007/s00382-014-2144-2): a read-only analysis of saved output, no run (progress entry "2026-12-21 — DTR:
causes ranked against Lindvall & Svensson").

Usage (run the root project's venv, which has netCDF4):
    python tools/dtr_causes.py stations [--run RUN] [--isd DIR] [--step9 FILE] [--ceres FILE] [--out FILE]
    python tools/dtr_causes.py night    [--run RUN] [--rows FILE] [--ncep DIR] [--out FILE]

Inputs (all only read):
- RUN: a model run with hourly stations (`stations/{tas,ts,rsds,rlds,rsdt,clt,shf,lhf,mrso,land,sfcwind}.npy`,
  `stations/time.npy`, `stations/stations.json`, `meta.json`) and, for `night`, the 5-daily 3-D snapshots
  `fields/{t,ts,tas,pblh}_<hour>.npy`. Default: the gate Earth year `ToyClimateModel/out/q56/gate_view`.
- ISD hourly 2 m temperature per station (`<isd>/<name>.npz`, `<isd>/isd.json`; `tools/isd_stations.py fetch`) and the
  station list `docs/plans/p8_step9_isd.toml`.
- `step9.json` of P8 step 9 (only echoed per station, for cross-checking the annual DTR).
- CERES EBAF Ed4.1 2001-2020 monthly climatology (`reference/raw/ceres_ebaf/CERES_EBAF_Ed4.1_2001-2020.nc`): cloud
  area, surface SW/LW down, TOA insolation; a 3 x 3 one-degree box mean at the station (about a T42 cell).
- NCEP R1 1991-2020 monthly climatology of surface sensible and latent heat flux (`reference/raw/ncep_{shtfl,lhtfl}`),
  a reanalysis used only as a reference for the evaporative fraction.

Outputs:
- `stations`: one JSON row per station with an ISD record (35 on the gate year): DTR, Tmax and Tmin errors over the
  calendar months observed at the station, the skin DTR, model and CERES cloud and surface radiation, evaporative
  fraction, soil water, night (0-5 h local) and midday (11-15 h) quantities; then a printed summary (means, counts,
  cross-station correlations and regressions).
- `night`: for the stations at local night (23-5 h) in the 00 UTC snapshots, the lowest-level-minus-skin inversion,
  the 2 m temperature's position in it, the PBL height; and the evaporative fraction against NCEP R1. JSON plus
  printed summary.

Daily max/min follow `tools/step9_stations.py`: hourly 2 m temperature over a local day (UTC + lon/15 h) with at
least 20 values, monthly means of months with at least 10 days.
"""
import argparse
import ast
import datetime as dt
import glob
import json
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import isd_stations  # noqa: E402
from step9_stations import local_days  # noqa: E402

TCM = pathlib.Path("/home/blue-whale/Projects/ToyClimateModel")
DEF_RUN = TCM / "out/q56/gate_view"
DEF_CERES = TCM / "reference/raw/ceres_ebaf/CERES_EBAF_Ed4.1_2001-2020.nc"
DEF_NCEP = TCM / "reference/raw"
STATION_FIELDS = ("tas", "ts", "rsds", "rlds", "clt", "shf", "lhf", "mrso", "land", "sfcwind", "rsdt")


def daily_maxmin(x, days, months, min_values=20):
    ok = ~np.isnan(x)
    d, v, m = days[ok], x[ok], months[ok]
    o = np.argsort(d, kind="stable")
    d, v, m = d[o], v[o], m[o]
    starts = np.r_[0, np.flatnonzero(np.diff(d)) + 1]
    n = np.diff(np.r_[starts, d.size])
    mx, mn = np.maximum.reduceat(v, starts), np.minimum.reduceat(v, starts)
    k = n >= min_values
    return mx[k], mn[k], m[starts][k]


def monthly(mx, mn, mm):
    """(12, 2): monthly mean daily max and min; NaN for months with fewer than 10 days."""
    out = np.full((12, 2), np.nan)
    for k in range(12):
        s = mm == k
        if s.sum() >= 10:
            out[k] = mx[s].mean(), mn[s].mean()
    return out


def load_ceres(path):
    import netCDF4
    nc = netCDF4.Dataset(path)
    mon = np.asarray(nc["time"][:], int) - 1  # the file is a 12-month climatology, time = 1..12
    cer = {}
    for v in ("cldarea_total_daynight_mon", "sfc_sw_down_all_mon", "sfc_sw_down_clr_c_mon", "sfc_lw_down_all_mon",
              "solar_mon"):
        a = np.asarray(nc[v][:], float)
        cer[v] = np.stack([a[mon == k].mean(0) for k in range(12)])
    return np.asarray(nc["lat"][:]), np.asarray(nc["lon"][:]), cer


def ceres_at(ceres, v, lat, lon):
    clat, clon, cer = ceres
    i = int(np.argmin(abs(clat - lat)))
    j = int(np.argmin(abs(clon - lon % 360)))
    ii = slice(max(i - 1, 0), i + 2)
    jj = [(j + d) % clon.size for d in (-1, 0, 1)]
    return cer[v][:, ii][:, :, jj].mean(axis=(1, 2))


def stations(args):
    run = pathlib.Path(args.run)
    isd_dir = pathlib.Path(args.isd)
    match = isd_stations.read_match()
    hour0 = dt.datetime.fromisoformat(json.loads((isd_dir / "isd.json").read_text())["hour0_utc"])
    step9 = json.loads(pathlib.Path(args.step9).read_text())["stations"] if args.step9 else {}
    meta = json.loads((run / "meta.json").read_text())
    info = json.loads((run / "stations/stations.json").read_text())
    names = [s["name"] for s in info["stations"]]
    t = np.load(run / "stations/time.npy").astype(float)
    sel = (t >= float(meta["config"]["climatology"]["start"])) & (t > 0)
    tt = t[sel]
    mhours = tt / 3600.0
    mmonth = np.minimum(((tt / float(meta["calendar"]["year"])) % 1.0 * 12).astype(int), 11)
    F = {f: np.load(run / f"stations/{f}.npy", mmap_mode="r") for f in STATION_FIELDS}
    ceres = load_ceres(args.ceres)
    rows = []
    for s in match:
        nm, lon, lat = s["name"], s["lon"], s["lat"]
        f = isd_dir / f"{nm}.npz"
        if nm not in names or not f.exists():
            continue
        j = names.index(nm)
        otas = np.load(f)["tas"].astype(float)
        od = local_days(np.arange(otas.size, dtype=float), lon)
        first = dt.date(hour0.year, hour0.month, hour0.day)
        mof = {int(x): (first + dt.timedelta(days=int(x))).month - 1 for x in np.unique(od)}
        om = np.vectorize(mof.get)(od)
        omx, omn, omm = daily_maxmin(otas, od, om)
        if omx.size == 0:
            continue
        obs_m = monthly(omx, omn, omm)
        md = local_days(mhours, lon)
        tas = F["tas"][sel, j].astype(float) - 273.15
        ts = F["ts"][sel, j].astype(float) - 273.15
        mod_m = monthly(*daily_maxmin(tas, md, mmonth))
        skin_m = monthly(*daily_maxmin(ts, md, mmonth))
        good = ~np.isnan(obs_m[:, 0]) & ~np.isnan(mod_m[:, 0])
        if not good.any():
            continue
        lo = lon - 360.0 if lon > 180.0 else lon
        lh = (mhours + lo / 15.0) % 24.0
        night, noon = lh < 5, (lh >= 11) & (lh < 15)
        mmw = np.isin(mmonth, np.flatnonzero(good))

        def mean(fld, mask=None):
            x = F[fld][sel, j].astype(float)
            return float(x[mmw if mask is None else (mmw & mask)].mean())

        lhf, shf = mean("lhf"), mean("shf")
        g = np.flatnonzero(good)
        r = {"name": nm, "half": s["half"], "lat": lat, "lon": lon, "months": int(good.sum()),
             "dtr_obs": float((obs_m[good, 0] - obs_m[good, 1]).mean()),
             "dtr_mod": float((mod_m[good, 0] - mod_m[good, 1]).mean()),
             "dtr_skin": float((skin_m[good, 0] - skin_m[good, 1]).mean()),
             "d_tmax": float((mod_m[good, 0] - obs_m[good, 0]).mean()),
             "d_tmin": float((mod_m[good, 1] - obs_m[good, 1]).mean()),
             "land": mean("land"), "clt_mod": mean("clt"), "rsds_mod": mean("rsds"), "rlds_mod": mean("rlds"),
             "rsdt_mod": mean("rsdt"), "lhf_mod": lhf, "shf_mod": shf, "ef_mod": lhf / (lhf + shf) if lhf + shf > 1 else float("nan"),
             "lhf_day": mean("lhf", noon), "shf_day": mean("shf", noon), "mrso_mod": mean("mrso"),
             "shf_night": mean("shf", night), "wind_night": mean("sfcwind", night),
             "ts_minus_tas_night": float((ts - tas)[mmw & night].mean()),
             "ts_minus_tas_day": float((ts - tas)[mmw & noon].mean()),
             "clt_ceres": float(ceres_at(ceres, "cldarea_total_daynight_mon", lat, lon)[g].mean()) / 100.0,
             "rsds_ceres": float(ceres_at(ceres, "sfc_sw_down_all_mon", lat, lon)[g].mean()),
             "rsds_cs_ceres": float(ceres_at(ceres, "sfc_sw_down_clr_c_mon", lat, lon)[g].mean()),
             "rlds_ceres": float(ceres_at(ceres, "sfc_lw_down_all_mon", lat, lon)[g].mean()),
             "rsdt_ceres": float(ceres_at(ceres, "solar_mon", lat, lon)[g].mean()),
             "step9_dtr": (step9.get(nm) or {}).get("dtr_annual_model_obs")}
        r["d_dtr"] = r["dtr_mod"] - r["dtr_obs"]
        r["ef_day"] = r["lhf_day"] / (r["lhf_day"] + r["shf_day"])
        rows.append(r)
    pathlib.Path(args.out).write_text(json.dumps(rows, indent=1))
    summarize(rows)


def summarize(rows):
    def A(k):
        return np.array([r[k] for r in rows], float)

    d, dtx, dtn = A("d_dtr"), A("d_tmax"), A("d_tmin")
    dc, dsw, dlw = A("clt_mod") - A("clt_ceres"), A("rsds_mod") - A("rsds_ceres"), A("rlds_mod") - A("rlds_ceres")
    print(f"stations {len(rows)}")
    print(f"DTR model {A('dtr_mod').mean():.2f} obs {A('dtr_obs').mean():.2f} skin {A('dtr_skin').mean():.2f}; "
          f"error mean {d.mean():.2f} median {np.median(d):.2f}, below at {(d < 0).sum()}")
    print(f"Tmax error mean {dtx.mean():.2f} median {np.median(dtx):.2f} low at {(dtx < 0).sum()}; "
          f"Tmin error mean {dtn.mean():.2f} median {np.median(dtn):.2f} high at {(dtn > 0).sum()}; "
          f"day share {dtx.mean() / d.mean():.2f}")
    print(f"2 m / skin DTR median {np.median(A('dtr_mod') / A('dtr_skin')):.2f}; skin >= obs at "
          f"{(A('dtr_skin') >= A('dtr_obs')).sum()}; skin - 2 m midday {A('ts_minus_tas_day').mean():.2f}, "
          f"night {A('ts_minus_tas_night').mean():.2f}")
    print(f"cloud model {A('clt_mod').mean():.3f} CERES {A('clt_ceres').mean():.3f} diff {dc.mean():.3f} "
          f"median {np.median(dc):.3f} low at {(dc < 0).sum()}")
    print(f"SW down model {A('rsds_mod').mean():.1f} CERES {A('rsds_ceres').mean():.1f} diff {dsw.mean():.1f} "
          f"median {np.median(dsw):.1f} high at {(dsw > 0).sum()}; TOA diff {(A('rsdt_mod') - A('rsdt_ceres')).mean():.2f}")
    print(f"LW down model {A('rlds_mod').mean():.1f} CERES {A('rlds_ceres').mean():.1f} diff {dlw.mean():.1f} "
          f"low at {(dlw < 0).sum()}")
    for nm, x in (("d_cloud", dc), ("d_SWdown", dsw), ("d_LWdown", dlw), ("land", A("land")),
                  ("wind_night", A("wind_night")), ("EF_day", A("ef_day")), ("soil_water", A("mrso_mod")),
                  ("skin-2m_night", A("ts_minus_tas_night"))):
        m = np.isfinite(x)
        print(f"r({nm}, d_DTR) = {np.corrcoef(x[m], d[m])[0, 1]:.2f}   mean {x[m].mean():.2f}")
    b, a = np.polyfit(dsw, d, 1)
    c = np.linalg.lstsq(np.c_[np.ones_like(d), dsw, dlw], d, rcond=None)[0]
    print(f"d_DTR = {a:.2f} + {b:.3f} d_SWdown; with d_LWdown: intercept {c[0]:.2f}")
    print(f"night shf {A('shf_night').mean():.1f} W/m2, EF_day {A('ef_day').mean():.2f}, soil water "
          f"{A('mrso_mod').mean():.1f} kg/m2")
    inl = A("land") > 0.9
    print(f"land > 0.9: {inl.sum()} stations, d_DTR mean {d[inl].mean():.2f} median {np.median(d[inl]):.2f}")


def bilinear(a, lat, lon, la, lo):
    lo %= 360.0
    i = min(max(int(np.searchsorted(-lat, -la)) - 1, 0), lat.size - 2)
    w = (la - lat[i]) / (lat[i + 1] - lat[i])
    dl = lon[1] - lon[0]
    j = int(lo // dl)
    u = (lo - j * dl) / dl
    j2 = (j + 1) % lon.size
    return (1 - w) * ((1 - u) * a[..., i, j] + u * a[..., i, j2]) + w * ((1 - u) * a[..., i + 1, j] + u * a[..., i + 1, j2])


def night(args):
    import netCDF4
    run = pathlib.Path(args.run)
    meta = json.loads((run / "meta.json").read_text())
    grid = meta["grid"] if isinstance(meta["grid"], dict) else ast.literal_eval(meta["grid"])
    lat = np.degrees(np.array(grid["lat"]))
    lon = np.array(grid["lon"])
    lon = np.degrees(lon) if lon.max() < 7 else lon
    start = float(meta["config"]["climatology"]["start"])
    rows = json.loads(pathlib.Path(args.rows).read_text())
    hours = sorted(int(f.split("_")[-1][:-4]) for f in glob.glob(str(run / "fields/t_*.npy")))
    hours = [h for h in hours if h * 3600 >= start]
    utc = {h % 24 for h in hours}
    print(f"snapshots {len(hours)}, UTC hours {sorted(utc)}")
    out = {}
    for r in rows:
        lo = r["lon"] - 360 if r["lon"] > 180 else r["lon"]
        lh = (min(utc) + lo / 15.0) % 24.0
        if not (lh < 5 or lh > 23):
            continue
        v = []
        for h in hours:
            t1 = np.asarray(np.load(run / f"fields/t_{h}.npy", mmap_mode="r")[-1])  # lowest model level
            v.append([bilinear(np.asarray(np.load(run / f"fields/{f}_{h}.npy", mmap_mode="r")), lat, lon,
                               r["lat"], r["lon"]) for f in ("ts", "tas", "pblh")]
                     + [bilinear(t1, lat, lon, r["lat"], r["lon"])])
        ts, tas, pb, tl = np.array(v).T
        inv = tl - ts
        frac = (tas - ts) / np.where(abs(inv) > 0.1, inv, np.nan)
        out[r["name"]] = {"local_h": round(lh, 1), "n": len(v), "t1_minus_ts": float(inv.mean()),
                          "tas_minus_ts": float((tas - ts).mean()), "frac_tas": float(np.nanmedian(frac)),
                          "pblh_median": float(np.median(pb)), "inversion_share": float((inv > 0).mean()),
                          "d_tmin": r["d_tmin"], "d_dtr": r["d_dtr"]}
    for k, x in out.items():
        print(f"{k:14s} " + " ".join(f"{a}={b:.2f}" if isinstance(b, float) else f"{a}={b}" for a, b in x.items()))
    a = np.array([[x["t1_minus_ts"], x["frac_tas"], x["pblh_median"], x["d_tmin"]] for x in out.values()])
    print(f"night stations {len(a)}: inversion mean {a[:, 0].mean():.2f} median {np.median(a[:, 0]):.2f}; "
          f"2 m position median {np.median(a[:, 1]):.2f}; PBL median {np.median(a[:, 2]):.0f} m; "
          f"r(inversion, d_Tmin) = {np.corrcoef(a[:, 0], a[:, 3])[0, 1]:.2f}")
    # evaporative fraction against NCEP R1 (reanalysis reference)
    ncep = {}
    for v in ("shtfl", "lhtfl"):
        d = netCDF4.Dataset(pathlib.Path(args.ncep) / f"ncep_{v}/{v}.sfc.mon.ltm.1991-2020.nc")
        ncep[v] = np.asarray(d[v][:], float).mean(0)
        nlat, nlon = np.asarray(d["lat"][:]), np.asarray(d["lon"][:])
    ef = []
    for r in rows:
        i, j = int(np.argmin(abs(nlat - r["lat"]))), int(np.argmin(abs(nlon - r["lon"] % 360)))
        s, la = ncep["shtfl"][i, j], ncep["lhtfl"][i, j]
        # a fraction only where both annual fluxes are upward (EF in [0, 1]) in the model and in NCEP
        if s + la > 20 and s >= 0 and la >= 0 and r["lhf_mod"] >= 0 and r["shf_mod"] > 0:
            ef.append((r["name"], la / (s + la), r["ef_mod"], r["d_dtr"], r["d_tmax"]))
            out.setdefault("ef_ncep", {})[r["name"]] = [round(la / (s + la), 3), round(r["ef_mod"], 3)]
    x = np.array([e[1:] for e in ef])
    for e in ef:
        print(f"EF {e[0]:14s} NCEP {e[1]:.2f} model {e[2]:.2f}")
    print(f"EF stations {len(x)}: median NCEP {np.median(x[:, 0]):.2f} model {np.median(x[:, 1]):.2f} median diff "
          f"{np.median(x[:, 1] - x[:, 0]):.2f}; r(dEF, d_DTR) = {np.corrcoef(x[:, 1] - x[:, 0], x[:, 2])[0, 1]:.2f}, "
          f"r(dEF, d_Tmax) = {np.corrcoef(x[:, 1] - x[:, 0], x[:, 3])[0, 1]:.2f}")
    pathlib.Path(args.out).write_text(json.dumps(out, indent=1))


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("stations")
    s.add_argument("--run", default=str(DEF_RUN))
    s.add_argument("--isd", default=str(ROOT / "out/isd"))
    s.add_argument("--step9", default=str(ROOT / "out/final/gate/step9_fix20/step9.json"))
    s.add_argument("--ceres", default=str(DEF_CERES))
    s.add_argument("--out", default=str(ROOT / "out/final/gate/dtr/rows.json"))
    n = sub.add_parser("night")
    n.add_argument("--run", default=str(DEF_RUN))
    n.add_argument("--rows", default=str(ROOT / "out/final/gate/dtr/rows.json"))
    n.add_argument("--ncep", default=str(DEF_NCEP))
    n.add_argument("--out", default=str(ROOT / "out/final/gate/dtr/night.json"))
    a = p.parse_args()
    pathlib.Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    {"stations": stations, "night": night}[a.cmd](a)


if __name__ == "__main__":
    main()
