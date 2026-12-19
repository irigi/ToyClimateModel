#!/usr/bin/env python3
"""Hourly station observations for P8 step 9 from NOAA ISD (Global Surface Hourly).

Usage:
    python tools/isd_stations.py match [--history out/isd/isd-history.csv]   # writes docs/plans/p8_step9_isd.toml
    python tools/isd_stations.py fetch [--out out/isd] [--years 2011-2020]  # one compact .npz per station

Source: NOAA National Centers for Environmental Information (2001): Global Surface Hourly (ISD), NCEI dataset
gov.noaa.ncdc:C00532; files https://noaa-global-hourly-pds.s3.amazonaws.com/<year>/<USAF><WBAN>.csv (the NOAA
Open Data copy of https://www.ncei.noaa.gov/data/global-hourly/access/). Format: "Federal Climate Complex Data
Documentation for Integrated Surface Data" (isd-format-document.pdf): TMP in 0.1 °C, WND speed in 0.1 m/s,
AA1-AA4 = period (h), depth (0.1 mm), condition, quality. Licence (the use constraints of NCEI's ISO record
gov.noaa.ncdc:C00532, read 2026-12-19): cite as above with the subset and the access date; distribution and use
liability disclaimers; no other restriction stated. Only derived statistics go into the repository.

Station matching (applied before any model output at these points was looked at; the station list of
docs/plans/p8_step9_stations.toml allows a coordinate fix, not a new station): the candidates are the ISD stations
within 50 km whose period of record covers 2016. Each is probed on its 2016 file (`probe`): the share of hours with
a temperature and with a 1-hour rain amount. Among those with a temperature in at least 70 % of the hours, the
choice is the first by (no 1-hour rain in at least half of the hours, no ICAO code, distance); if none has 70 %,
the candidate with the most temperature hours. (A first rule took the nearest ICAO station whose catalogued period
of record covered 2011-2020; four of its picks had files with 0-38 % of the hours, so the rule now measures.)

Hourly series (UTC hours from the first year's 1 January 00 UTC):
- tas, sfcwind: from routine reports (FM-15 METAR, FM-12 SYNOP, SAO, AUTO, SY-MT, SA-AU, S-S-A), the report
  nearest the full hour within 30 min; quality codes 2, 3, 6, 7 (suspect, erroneous) dropped; wind type 9 kept
  only for calm (speed 0).
- precip (mm in the hour): an AA group with period 01 h from a routine report (no FM-16 SPECI, whose amounts run
  from the last routine report), at the report's hour rounded to the nearest; condition 2 (trace) is 0 mm;
  conditions 1, 5, 7 (impossible, begin deleted/missing period) and quality 2, 3, 6, 7 dropped; condition 9 means no
  condition given (the usual code), not a missing amount. Condition 3 ("begin accumulated period", whose amount
  should be missing) is KEPT in a 1-hour group when it has an amount: from 2013-2014 the SYNOP 1-hour groups of
  Paris-CDG, Guadalajara and Rensjön carry every non-zero amount with condition 3 and every zero with 9 or 2 (Paris
  2016: 527 amounts with 3, none non-zero otherwise); dropping them would leave only dry hours. Read as a coding
  change, checked by the annual totals before and after it at each station (out/isd/isd.json, "annual_mm"). Hours without such a report are missing (NaN).
"""
import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):  # the machine is shared: at most 2 threads
    os.environ[_v] = str(min(2, int(os.environ.get(_v) or 2)))
import argparse
import csv
import datetime as dt
import json
import math
import pathlib
import re
import subprocess
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
STATIONS = ROOT / "docs/plans/p8_step9_stations.toml"
MATCH = ROOT / "docs/plans/p8_step9_isd.toml"
URL = "https://noaa-global-hourly-pds.s3.amazonaws.com/{year}/{id}.csv"
SOURCE = ("NOAA National Centers for Environmental Information (2001): Global Surface Hourly (ISD), "
          "dataset gov.noaa.ncdc:C00532")
LICENCE = ("NCEI ISO record gov.noaa.ncdc:C00532, use constraints: cite as 'NOAA National Centers for Environmental "
           "Information (2001): Global Surface Hourly [subset]. [access date]'; NOAA/NCEI distribution and use "
           "liability disclaimers; no other restriction stated (read 2026-12-19)")
ROUTINE = {"FM-15", "FM-12", "SAO", "AUTO", "SY-MT", "SA-AU", "S-S-A", "SY-SA", "SY-AU", "SY-AE", "AERO", "SURF"}
BAD_Q = set("2367")
RADIUS_KM = 50.0


def stations():
    """The 36 stations of the committed list: name, lat, lon (degrees east, 0-360), koppen, half."""
    txt = STATIONS.read_text()
    out = []
    for n, la, lo, k, h in re.findall(r'name = "(.*)"\nlat = (.*)\nlon = (.*)\n# koppen (.*)\n# half (.*)', txt):
        out.append({"name": n, "lat": float(la), "lon": float(lo), "koppen": k.strip(), "half": h.strip()})
    return out


def km(la1, lo1, la2, lo2):
    a, b, c, d = map(math.radians, (la1, lo1, la2, lo2))
    x = math.sin(a) * math.sin(c) + math.cos(a) * math.cos(c) * math.cos(b - d)
    return 6371.0 * math.acos(max(-1.0, min(1.0, x)))


PROBE_YEAR = 2016
MIN_TAS = 0.70
MIN_PR = 0.50


def probe(isd_id, cache, raw, year=PROBE_YEAR):
    """(share of hours with a temperature, share with a 1-hour rain amount) in one year's file; cached."""
    key = f"{isd_id}_{year}"
    if key in cache:
        return cache[key]
    c = pathlib.Path(raw) / f"probe_{key}.csv"
    for attempt in range(3):
        r = subprocess.run(["curl", "-sS", "-f", "-m", "600", "-o", str(c), URL.format(year=year, id=isd_id)],
                           capture_output=True, text=True)
        if r.returncode == 0 or "404" in r.stderr:
            break
    if r.returncode != 0 and "404" not in r.stderr:  # a network failure is not a measurement: stop, cache nothing
        c.unlink(missing_ok=True)
        raise RuntimeError(f"probe {isd_id} {year}: {r.stderr.strip()[:200]}")
    if r.returncode != 0:  # no file for that year: the candidate has no hours
        cache[key] = (0.0, 0.0)
    else:
        t0 = dt.datetime(year, 1, 1, tzinfo=dt.timezone.utc)
        n = int((dt.datetime(year + 1, 1, 1, tzinfo=dt.timezone.utc) - t0).total_seconds() // 3600)
        tas, _, pr = parse(c, t0, n)
        cache[key] = (round(float(np.mean(~np.isnan(tas))), 4), round(float(np.mean(~np.isnan(pr))), 4))
    c.unlink(missing_ok=True)
    return cache[key]


def match(history, sts=None, probe_fn=None, log=print):
    """The ISD station of each list station, by the rule in the module docstring."""
    rows = [r for r in csv.DictReader(open(history)) if r["LAT"] and r["LON"]
            and not (float(r["LAT"]) == 0.0 and float(r["LON"]) == 0.0)]
    y0, y1 = f"{PROBE_YEAR}0101", f"{PROBE_YEAR}1231"
    out = []
    for s in sts or stations():
        lo = s["lon"] - 360.0 if s["lon"] > 180.0 else s["lon"]
        cand = []
        for r in rows:
            if r["BEGIN"] > y0 or r["END"] < y1:
                continue
            d = km(s["lat"], lo, float(r["LAT"]), float(r["LON"]))
            if d <= RADIUS_KM:
                tc, pc = probe_fn(r["USAF"] + r["WBAN"])
                cand.append((d, r, tc, pc))
        ok = [x for x in cand if x[2] >= MIN_TAS]
        if ok:
            d, r, tc, pc = min(ok, key=lambda x: (x[3] < MIN_PR, not x[1]["ICAO"].strip(), x[0]))
            rule = (f"temperature in >= {MIN_TAS:.0%} of {PROBE_YEAR}'s hours; "
                    + ("1-hour rain in >= 50 %; " if pc >= MIN_PR else "no candidate with 1-hour rain; ")
                    + ("ICAO; " if r["ICAO"].strip() else "") + "nearest")
        elif cand:
            d, r, tc, pc = max(cand, key=lambda x: x[2])
            rule = f"no candidate with temperature in {MIN_TAS:.0%} of {PROBE_YEAR}'s hours: the most"
        else:
            out.append({**s, "isd": None, "rule": f"no ISD station within {RADIUS_KM:.0f} km"})
            continue
        out.append({**s, "isd": r["USAF"] + r["WBAN"], "isd_name": r["STATION NAME"].strip(),
                    "icao": r["ICAO"].strip(), "isd_lat": float(r["LAT"]), "isd_lon": float(r["LON"]),
                    "isd_elev_m": float(r["ELEV(M)"]) if r["ELEV(M)"] else None, "distance_km": round(d, 1),
                    "rule": rule, "record": f"{r['BEGIN']}-{r['END']}",
                    f"probe_{PROBE_YEAR}": {"tas": tc, "precip_1h": pc}, "candidates": len(cand)})
        log(f"{s['name']:14s} {len(cand):2d} candidates -> {out[-1]['isd']} {out[-1]['isd_name'][:22]:22s} "
            f"{d:5.1f} km tas {tc:.2f} pr1h {pc:.2f}")
    return out


def write_match(m, path=MATCH):
    lines = ["# P8 step 9: the NOAA ISD station of each station of p8_step9_stations.toml, chosen by the rule of",
             "# tools/isd_stations.py (written by `isd_stations.py match`, before any model output at these points",
             f"# was looked at). Source: {SOURCE}.", ""]
    for s in m:
        lines.append("[[station]]")
        for k in ("name", "koppen", "half", "lat", "lon", "isd", "isd_name", "icao", "isd_lat", "isd_lon",
                  "isd_elev_m", "distance_km", "rule", "record", "candidates", f"probe_{PROBE_YEAR}"):
            v = s.get(k)
            if v is None:
                continue
            if isinstance(v, dict):
                v = "{ " + ", ".join(f"{a} = {json.dumps(b)}" for a, b in v.items()) + " }"
                lines.append(f"{k} = {v}")
            else:
                lines.append(f"{k} = {json.dumps(v, ensure_ascii=False)}")
        lines.append("")
    path.write_text("\n".join(lines))


def read_match(path=MATCH):
    import tomllib
    return tomllib.loads(pathlib.Path(path).read_text())["station"]


def _num(field, idx, scale, missing):
    v = field.split(",")[idx]
    if v.lstrip("+-") == missing:
        return None
    return int(v) / scale


def parse(csv_path, t0, n_hours):
    """Hourly tas (°C), sfcwind (m/s), precip (mm per hour) from one ISD year file, on the hour grid from t0."""
    tas = np.full(n_hours, np.nan, np.float32)
    wnd = np.full(n_hours, np.nan, np.float32)
    pr = np.full(n_hours, np.nan, np.float32)
    dtas = np.full(n_hours, 99.0, np.float32)
    dwnd = np.full(n_hours, 99.0, np.float32)
    with open(csv_path, newline="") as f:
        for r in csv.DictReader(f):
            rt = r.get("REPORT_TYPE", "").strip()
            if rt not in ROUTINE:
                continue
            t = dt.datetime.fromisoformat(r["DATE"]).replace(tzinfo=dt.timezone.utc)
            h = (t - t0).total_seconds() / 3600.0
            i = int(round(h))
            if i < 0 or i >= n_hours:
                continue
            off = abs(h - i)
            if off > 0.5:
                continue
            tm = r.get("TMP", "")
            if tm and tm.split(",")[1] not in BAD_Q and off < dtas[i]:
                v = _num(tm, 0, 10.0, "9999")
                if v is not None:
                    tas[i] = v
                    dtas[i] = off
            w = r.get("WND", "")
            if w:
                p = w.split(",")
                if len(p) == 5 and p[4] not in BAD_Q and off < dwnd[i]:
                    v = _num(w, 3, 10.0, "9999")
                    if v is not None and (p[2] != "9" or v == 0.0):
                        wnd[i] = v
                        dwnd[i] = off
            for g in ("AA1", "AA2", "AA3", "AA4"):
                a = r.get(g, "")
                if not a:
                    continue
                p = a.split(",")
                if len(p) != 4 or p[0] != "01" or p[3] in BAD_Q or p[2] in set("157"):
                    continue
                if p[1] == "9999":
                    continue
                v = 0.0 if p[2] == "2" else int(p[1]) / 10.0
                pr[i] = v if np.isnan(pr[i]) else max(pr[i], v)
    return tas, wnd, pr


def fetch(out, years, log=print):
    out = pathlib.Path(out)
    raw = out / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    y0, y1 = years
    t0 = dt.datetime(y0, 1, 1, tzinfo=dt.timezone.utc)
    n = int((dt.datetime(y1 + 1, 1, 1, tzinfo=dt.timezone.utc) - t0).total_seconds() // 3600)
    info = {"source": SOURCE, "url": URL, "licence": LICENCE, "years": [y0, y1],
            "accessed": dt.date.today().isoformat(), "hour0_utc": t0.isoformat(), "stations": {}}
    for s in read_match():
        if not s.get("isd"):
            info["stations"][s["name"]] = {"isd": None, "note": s["rule"]}
            continue
        f = out / f"{s['name']}.npz"
        if f.exists():
            d = np.load(f)
            tas, wnd, pr = d["tas"], d["sfcwind"], d["precip"]
            missing_years = [int(x) for x in d["missing_years"]]
        else:
            tas = np.full(n, np.nan, np.float32)
            wnd = tas.copy()
            pr = tas.copy()
            missing_years = []
            for y in range(y0, y1 + 1):
                c = raw / f"{s['isd']}_{y}.csv"
                r = subprocess.run(["curl", "-sS", "-f", "-m", "300", "-o", str(c),
                                    URL.format(year=y, id=s["isd"])], capture_output=True, text=True)
                if r.returncode != 0:
                    missing_years.append(y)
                    log(f"  {s['name']} {y}: no file ({r.stderr.strip()[:80]})")
                    c.unlink(missing_ok=True)
                    continue
                a, b, p = parse(c, t0, n)
                for dst, src in ((tas, a), (wnd, b), (pr, p)):
                    ok = ~np.isnan(src)
                    dst[ok] = src[ok]
                c.unlink()
            np.savez_compressed(f, tas=tas, sfcwind=wnd, precip=pr, missing_years=np.array(missing_years))
        cov = {k: round(float(np.mean(~np.isnan(v))), 3) for k, v in (("tas", tas), ("sfcwind", wnd), ("precip", pr))}
        annual = {}
        for y in range(y0, y1 + 1):  # 1-hour amounts summed, scaled by the year's share of hours with an amount
            a = int((dt.datetime(y, 1, 1, tzinfo=dt.timezone.utc) - t0).total_seconds() // 3600)
            b = int((dt.datetime(y + 1, 1, 1, tzinfo=dt.timezone.utc) - t0).total_seconds() // 3600)
            v = ~np.isnan(pr[a:b])
            if v.mean() >= 0.3:
                annual[str(y)] = round(float(np.nansum(pr[a:b]) / v.mean()), 0)
        info["stations"][s["name"]] = {"isd": s["isd"], "isd_name": s["isd_name"], "coverage": cov,
                                       "missing_years": missing_years, "annual_mm": annual}
        log(f"{s['name']:14s} {s['isd']} coverage tas {cov['tas']:.2f} wind {cov['sfcwind']:.2f} "
            f"precip(1 h) {cov['precip']:.2f}")
    (out / "isd.json").write_text(json.dumps(info, indent=1, ensure_ascii=False))
    return info


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=["match", "fetch"])
    ap.add_argument("--history", default=str(ROOT / "out/isd/isd-history.csv"))
    ap.add_argument("--out", default=str(ROOT / "out/isd"))
    ap.add_argument("--years", default="2011-2020")
    a = ap.parse_args(argv)
    if a.what == "match":
        cf = pathlib.Path(a.out) / "probe.json"
        cache = json.loads(cf.read_text()) if cf.exists() else {}
        (pathlib.Path(a.out) / "raw").mkdir(parents=True, exist_ok=True)

        def pf(i):
            v = probe(i, cache, pathlib.Path(a.out) / "raw")
            cf.write_text(json.dumps(cache))
            return v
        write_match(match(a.history, probe_fn=pf))
        return 0
    y0, y1 = (int(x) for x in a.years.split("-"))
    fetch(a.out, (y0, y1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
