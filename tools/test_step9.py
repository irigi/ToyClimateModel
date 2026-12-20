"""Tests of tools/step9_stations.py and tools/isd_stations.py (P8 step 9).

RULE (written 2026-12-19 before the first run of this test):

1. Rain generator, closed form: for random predictors the expected exceedance shares equal the mean of 200 Monte
   Carlo draws of `rain_sample` within 3 standard errors (0.3, 2 and 20 mm/h); the expected point rain per hour
   equals R to 1e-9 relative (no water is made); p in [0, 1]; R = 0 gives no rain.
2. Fit, rain: observations made by the generator itself with known parameters (8 synthetic stations, different
   predictors) are matched by the fit to 2 % in every statistic (the parameters themselves need not come back:
   several give the same three shares).
3. Wind: the mixture quantile equals the empirical 95th percentile of 200 000 draws to 1 %; for one hour with
   σ → small, the quantile is U e^{m0} (amended after the first run: σ is clipped at 1e-3, so the quantile is
   U e^{m0 + 1.645e-3 - 5e-7}; the check now uses that, to 1e-4); the fit matches synthetic 95th percentiles made with known φ to 1 %.
4. Observations: `obs_stats` on a synthetic ISD file: wet share, P(≥2), P(≥20) equal the (n+0.5)/(N+1) of the
   series; the wind 95th percentile equals numpy's; a station whose diurnal cycle is a 10 K sine has a monthly
   DTR of 10 K ± 0.05 K in every month (amended after the first run: with the station at 37.5°E the hourly samples
   fall half an hour off the peak, 10 cos 7.5° = 9.914 K, which the tool reported; the check now puts the station
   at 45°E, where samples hit the peak); fewer than two years of valid hours give no statistic.
5. The held-out half enters nothing before the score: on a synthetic run with observations, changing every
   score-half observation leaves the fitted parameters bitwise unchanged, and changes the score.
6. ISD parsing: a hand-written ISD csv with a METAR (1-h amount 2.5 mm at :53), a trace, a SPECI (ignored), a
   condition-1 amount (dropped), a suspect temperature (dropped) and a calm wind gives exactly the expected
   hourly values (amended 2026-12-19: condition 3 is now kept in 1-hour groups, see isd_stations.py; the dropped
   case uses condition 1, and a SYNOP 1-hour amount with condition 3 at 04 UTC is kept).
7. Station matching (rewritten with the rule, 2026-12-19, before any model output: the first rule trusted the
   catalogued period of record; the new one measures each candidate's 2016 file): with a probe that reports the
   shares, a candidate with 1-hour rain is taken over nearer ICAO stations without; a station under 70 %
   temperature hours is never taken while another qualifies; a record that does not cover 2016 is not a
   candidate; when no candidate reaches 70 %, the one with the most temperature hours.
8. (added after the code review, 2026-12-19) A run whose stations never rain is scored without error: every rain row
   with an observation is "not met" (False), none crashes; an observed share with no event (no hour >= 20 mm) is
   "no record" (None) for the P(>=2 and >=20) row, and the score compares raw shares, not the smoothed ones.
9. (added 2026-12-20, after the gate year's run printed "Mean of empty slice") A station whose temperature has enough
   hours but no day with 20 hourly values (here 19 a day) has no DTR record: its DTR row is None,
   not False, and no RuntimeWarning is raised.

Usage: .venv/bin/python -I tools/test_step9.py
"""
import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):  # the machine is shared: at most 2 threads
    os.environ[_v] = str(min(2, int(os.environ.get(_v) or 2)))
import json
import math
import pathlib
import sys
import tempfile
import warnings

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import isd_stations as isd  # noqa: E402
import step9_stations as s9  # noqa: E402

FAILS = []


def check(name, ok, detail=""):
    print(("ok   " if ok else "FAIL ") + name + (f"  ({detail})" if detail else ""))
    if not ok:
        FAILS.append(name)


def synth_pred(rng, n=8760, wet=0.15, scale=1.0, conv=0.5):
    R = np.where(rng.random(n) < wet, rng.gamma(0.7, scale, n), 0.0)
    c = np.clip(rng.normal(conv, 0.25, n), 0, 1) * (R > 0)
    cape = rng.gamma(1.5, 600.0, n)
    pw = rng.uniform(5, 60, n)
    u = rng.gamma(3.0, 1.5, n)
    return (R, c, cape, pw, u)


def t1():
    rng = np.random.default_rng(1)
    th = np.array([math.log(1.5), 0.8, 0.3, 0.2, -0.1, -0.3, 0.4])
    pred = synth_pred(rng)
    ex = s9.rain_stats(th, pred)
    draws = np.array([s9.rain_sample(th, pred, rng) for _ in range(200)])
    for k, x in (("wet", s9.WET), ("p2", 2.0), ("p20", 20.0)):
        per = (draws >= x).mean(axis=1)
        se = per.std() / math.sqrt(len(per))
        check(f"1. closed form = Monte Carlo, {k}", abs(per.mean() - ex[k]) <= 3 * se + 1e-12,
              f"{ex[k]:.5g} vs {per.mean():.5g} ± {se:.2g}")
    p, k, lam = s9.rain_terms(th, *pred)
    mean = p * lam * s9._gammaf(1.0 + 1.0 / k)
    pos = pred[0] > 0
    check("1. expected point rain = R", np.allclose(mean[pos], pred[0][pos], rtol=1e-9, atol=0),
          f"max rel {np.max(np.abs(mean[pos] / pred[0][pos] - 1)):.1e}")
    check("1. p in [0,1], R = 0 gives none", (p >= 0).all() and (p <= 1).all() and (p[~pos] == 0).all()
          and (s9.rain_sample(th, pred, rng)[~pos] == 0).all())


def t2():
    rng = np.random.default_rng(2)
    th = np.array([math.log(1.2), 0.6, 0.2, 0.3, 0.0, -0.2, 0.3])
    items = []
    for i in range(8):
        pred = synth_pred(rng, wet=0.05 + 0.04 * i, scale=0.3 + 0.25 * i, conv=0.1 + 0.1 * i)
        items.append((pred, s9.rain_stats(th, pred)))
    fit, loss = s9.fit_rain(items)
    worst = max(abs(s9.rain_stats(fit, p)[k] / o[k] - 1) for p, o in items for k in ("wet", "p2", "p20"))
    check("2. rain fit reproduces generator-made statistics to 2 %", worst <= 0.02, f"worst {worst:.3%}, loss {loss:.2e}")


def t3():
    rng = np.random.default_rng(3)
    u = rng.gamma(3.0, 1.5, 8760)
    g = u + rng.gamma(2.0, 1.0, 8760)
    phi = np.array([0.1, math.log(0.25), 0.5])
    q = s9.wind_quantile(phi, u, g)
    d = np.concatenate([s9.wind_sample(phi, u, g, rng) for _ in range(23)])
    e = np.percentile(d, 95)
    check("3. wind mixture quantile = empirical", abs(q / e - 1) <= 0.01, f"{q:.4f} vs {e:.4f}")
    one = s9.wind_quantile(np.array([0.2, -12.0, 0.0]), np.array([7.0]), np.array([7.0]))
    want = 7.0 * math.exp(0.2 + 1.6448536 * 1e-3 - 0.5e-6)
    check("3. small σ (clipped at 1e-3): quantile = U e^(m0 + 1.645 σ - σ²/2)", abs(one / want - 1) < 1e-4,
          f"{one:.5f} vs {want:.5f}")
    items = []
    for i in range(6):
        uu = rng.gamma(2.0 + i, 1.0, 4000)
        gg = uu * (1.2 + 0.2 * i)
        items.append(((uu, gg), s9.wind_quantile(phi, uu, gg)))
    ph, loss = s9.fit_wind(items)
    worst = max(abs(s9.wind_quantile(ph, *x) / o - 1) for x, o in items)
    check("3. wind fit reproduces synthetic 95th percentiles to 1 %", worst <= 0.01, f"worst {worst:.3%}")


def write_npz(path, n, rng, dtr=10.0, lon=0.0, precip_cov=1.0):
    h = np.arange(n)
    local = (h + lon / 15.0) % 24
    tas = (15 + 0.5 * dtr * np.sin(2 * np.pi * (local - 9) / 24)).astype(np.float32)
    wnd = rng.gamma(3, 1.5, n).astype(np.float32)
    pr = np.where(rng.random(n) < 0.1, rng.gamma(0.6, 3.0, n), 0.0).astype(np.float32)
    pr[rng.random(n) > precip_cov] = np.nan
    np.savez_compressed(path, tas=tas, sfcwind=wnd, precip=pr, missing_years=np.array([]))
    return tas, wnd, pr


def t4():
    rng = np.random.default_rng(4)
    with tempfile.TemporaryDirectory() as d:
        n = 3 * 8760
        tas, wnd, pr = write_npz(pathlib.Path(d) / "a.npz", n, rng, lon=45.0)
        o = s9.obs_stats(pathlib.Path(d) / "a.npz", 45.0, "2011-01-01T00:00:00+00:00")
        v = pr[~np.isnan(pr)]
        ok = all(abs(o[k] - (np.sum(v >= x) + 0.5) / (v.size + 1)) < 1e-12
                 for k, x in (("wet", 0.3), ("p2", 2.0), ("p20", 20.0)))
        check("4. obs shares = (n+0.5)/(N+1)", ok)
        check("4. obs wind 95th = numpy", abs(o["wind95"] - np.percentile(wnd, 95)) < 1e-9)
        md = [x for x in o["dtr_monthly"] if x is not None]
        check("4. 10 K sine: monthly DTR 10 K ± 0.05", len(md) == 12 and max(abs(x - 10) for x in md) <= 0.05,
              f"{min(md):.3f}-{max(md):.3f}")
        write_npz(pathlib.Path(d) / "b.npz", n, rng, precip_cov=0.5)
        o = s9.obs_stats(pathlib.Path(d) / "b.npz", 0.0, "2011-01-01T00:00:00+00:00")
        check("4. under two years of rain hours: no rain statistic", "wet" not in o and "wind95" in o)


def fake_run(d, rng, names, lons):
    st = d / "stations"
    st.mkdir(parents=True)
    n = 2190  # a quarter of a year: the check is about what enters the fit, not about the fit
    t = (np.arange(n) + 1) * 3600.0
    np.save(st / "time.npy", t)
    k = len(names)
    hour = (t / 3600.0)[:, None] + np.asarray(lons)[None, :] / 15.0
    flds = {"precip": np.where(rng.random((n, k)) < 0.2, rng.gamma(0.7, 1.0, (n, k)), 0.0) / 3600.0,
            "cape": rng.gamma(1.5, 500.0, (n, k)), "pw": rng.uniform(5, 60, (n, k)),
            "sfcwind": rng.gamma(3, 1.3, (n, k)),
            "tas": 288 + 4 * np.sin(2 * np.pi * (hour % 24 - 9) / 24) + rng.normal(0, 0.2, (n, k))}
    flds["precip_conv"] = flds["precip"] * rng.uniform(0, 1, (n, k))
    flds["gust"] = flds["sfcwind"] * 1.4
    for f, a in flds.items():
        np.save(st / f"{f}.npy", a.astype(np.float32))
    (st / "stations.json").write_text(json.dumps({"fields": list(flds), "stations": [
        {"name": nm, "lat": 0.0, "lon": lo} for nm, lo in zip(names, lons)]}))
    (d / "meta.json").write_text(json.dumps({"calendar": {"year": 8760 * 3600.0}, "config": {}}))


def t5():
    rng = np.random.default_rng(5)
    match = isd.read_match()
    with tempfile.TemporaryDirectory() as d:
        d = pathlib.Path(d)
        fake_run(d / "run", rng, [s["name"] for s in match], [s["lon"] for s in match])
        obs = d / "isd"
        obs.mkdir()
        (obs / "isd.json").write_text(json.dumps({"source": "synthetic", "url": "-", "licence": "-",
                                                  "years": [2011, 2013], "accessed": "-",
                                                  "hour0_utc": "2011-01-01T00:00:00+00:00"}))
        for s in match:
            write_npz(obs / f"{s['name']}.npz", 3 * 8760, np.random.default_rng(hash(s["name"]) % 1000), lon=s["lon"])
        quiet = lambda *a: None  # noqa: E731
        r1 = s9.run_step9(d / "run", d / "o1", obs, log=quiet)
        for s in match:
            if s["half"] == "score":
                write_npz(obs / f"{s['name']}.npz", 3 * 8760, np.random.default_rng(7), dtr=2.0, lon=s["lon"])
        r2 = s9.run_step9(d / "run", d / "o2", obs, log=quiet)
        g1, g2 = r1["generator"], r2["generator"]
        check("5. score-half observations leave the fit bitwise unchanged",
              g1["rain_theta"] == g2["rain_theta"] and g1["wind_phi"] == g2["wind_phi"])
        sc1 = {n: v["obs"] for n, v in r1["stations"].items() if v["half"] == "score"}
        sc2 = {n: v["obs"] for n, v in r2["stations"].items() if v["half"] == "score"}
        check("5. and change the score", sc1 != sc2)
        check("5. outputs written", (d / "o1/step9.json").exists() and (d / "o1/step9_scores.png").exists()
              and len(list((d / "o1/tables").glob("*.csv"))) == len(match))


def t6():
    hdr = '"STATION","DATE","REPORT_TYPE","WND","TMP","AA1","AA2"\n'
    rows = [
        '"X","2015-01-01T00:53:00","FM-15","330,5,N,0026,5","+0239,5","01,0025,9,5",',   # hour 1: 2.5 mm, 2.6 m/s
        '"X","2015-01-01T01:53:00","FM-15","330,5,N,0010,5","+0241,2","01,0000,2,5",',   # hour 2: trace -> 0; T suspect
        '"X","2015-01-01T02:10:00","FM-16","330,5,N,0090,5","+0300,5","01,0050,9,5",',   # SPECI ignored
        '"X","2015-01-01T02:53:00","FM-15","999,9,9,0000,5","+0200,5","01,0012,1,5",',   # calm; condition 1 dropped
        '"X","2015-01-01T04:00:00","FM-12","999,9,9,9999,5","+9999,9","01,0008,3,1",',   # SYNOP, condition 3 kept
    ]
    with tempfile.TemporaryDirectory() as d:
        f = pathlib.Path(d) / "x.csv"
        f.write_text(hdr + "\n".join(rows) + "\n")
        import datetime as dt
        tas, wnd, pr = isd.parse(f, dt.datetime(2015, 1, 1, tzinfo=dt.timezone.utc), 5)
    exp_pr = [np.nan, 2.5, 0.0, np.nan, 0.8]
    exp_t = [np.nan, 23.9, np.nan, 20.0, np.nan]
    exp_w = [np.nan, 2.6, 1.0, 0.0, np.nan]
    same = lambda a, b: np.allclose(a, b, equal_nan=True, atol=1e-6)  # noqa: E731
    check("6. ISD parse: rain", same(pr, exp_pr), str(pr))
    check("6. ISD parse: temperature", same(tas, exp_t), str(tas))
    check("6. ISD parse: wind", same(wnd, exp_w), str(wnd))


def t7():
    shares = {"10000199999": (0.20, 0.0),   # nearest, ICAO, too few hours
              "10000299999": (0.90, 0.0),   # 5 km, no ICAO
              "10000399999": (0.95, 0.0),   # 10 km, ICAO
              "10000499999": (0.95, 0.80),  # 30 km, ICAO, 1-hour rain
              "10000599999": (0.99, 0.99),  # 3 km, record ends 2015: not a candidate
              "20000199999": (0.30, 0.0), "20000299999": (0.50, 0.0)}
    with tempfile.TemporaryDirectory() as d:
        f = pathlib.Path(d) / "h.csv"
        f.write_text('"USAF","WBAN","STATION NAME","CTRY","STATE","ICAO","LAT","LON","ELEV(M)","BEGIN","END"\n'
                     '"100001","99999","A","","","AAAA","+10.001","+020.000","+1","19900101","20250101"\n'
                     '"100002","99999","B","","","","+10.045","+020.000","+1","19900101","20250101"\n'
                     '"100003","99999","C","","","CCCC","+10.090","+020.000","+1","19900101","20250101"\n'
                     '"100004","99999","D","","","DDDD","+10.270","+020.000","+1","19900101","20250101"\n'
                     '"100005","99999","E","","","EEEE","+10.027","+020.000","+1","19900101","20151231"\n'
                     '"200001","99999","F","","","FFFF","+30.010","+020.000","+1","19900101","20250101"\n'
                     '"200002","99999","G","","","","+30.200","+020.000","+1","19900101","20250101"\n')
        sts = [{"name": "a", "lat": 10.0, "lon": 20.0, "koppen": "x", "half": "fit"},
               {"name": "b", "lat": 30.0, "lon": 20.0, "koppen": "x", "half": "fit"}]
        m = isd.match(f, sts, probe_fn=lambda i: shares[i], log=lambda *a: None)
        shares["10000499999"] = (0.95, 0.10)
        m2 = isd.match(f, sts[:1], probe_fn=lambda i: shares[i], log=lambda *a: None)
    check("7. 1-hour rain first; too few hours and a short record excluded", m[0]["isd"] == "10000499999", m[0]["isd"])
    check("7. without rain: ICAO before a nearer station without", m2[0]["isd"] == "10000399999", m2[0]["isd"])
    check("7. none reaches 70 %: the most temperature hours", m[1]["isd"] == "20000299999"
          and m[1]["rule"].startswith("no candidate"), m[1]["rule"])


def t8():
    rng = np.random.default_rng(8)
    match = isd.read_match()
    with tempfile.TemporaryDirectory() as d:
        d = pathlib.Path(d)
        fake_run(d / "run", rng, [s["name"] for s in match], [s["lon"] for s in match])
        z = np.load(d / "run/stations/precip.npy")
        np.save(d / "run/stations/precip.npy", np.zeros_like(z))
        np.save(d / "run/stations/precip_conv.npy", np.zeros_like(z))
        obs = d / "isd"
        obs.mkdir()
        (obs / "isd.json").write_text(json.dumps({"source": "synthetic", "url": "-", "licence": "-",
                                                  "years": [2011, 2013], "accessed": "-",
                                                  "hour0_utc": "2011-01-01T00:00:00+00:00"}))
        for s in match:
            write_npz(obs / f"{s['name']}.npz", 3 * 8760, np.random.default_rng(3), lon=s["lon"])
            f = np.load(obs / f"{s['name']}.npz")
            pr = np.minimum(f["precip"], 15.0)  # no hour >= 20 mm
            np.savez_compressed(obs / f"{s['name']}.npz", tas=f["tas"], sfcwind=f["sfcwind"], precip=pr,
                                missing_years=f["missing_years"])
        r = s9.run_step9(d / "run", d / "o", obs, log=lambda *a: None)
        st = r["stations"]
        check("8. never-raining run: scored, wet-hour row not met everywhere",
              all(v["rows"]["wet_hours"] is False for v in st.values()))
        check("8. no observed hour >= 20 mm: the P row is no record",
              all(v["rows"]["p_ge_2_and_20"] is None and v["obs"]["p20_raw"] is None for v in st.values()))
        o = s9.obs_stats(obs / f"{match[0]['name']}.npz", match[0]["lon"], "2011-01-01T00:00:00+00:00")
        check("8. the score's shares are raw", o["wet_raw"] == o["n_wet"] / o["precip_hours"] and o["wet"] != o["wet_raw"])
        # 9. temperature in 19 hours of each UTC day: two years of hours, but no day with 20 values -> no DTR record
        f = np.load(obs / f"{match[0]['name']}.npz")
        tas = f["tas"].copy()
        tas[np.arange(tas.size) % 24 >= 19] = np.nan
        np.savez_compressed(obs / f"{match[0]['name']}.npz", tas=tas, sfcwind=f["sfcwind"], precip=f["precip"],
                            missing_years=f["missing_years"])
        with warnings.catch_warnings():
            warnings.simplefilter("error", RuntimeWarning)
            try:
                r = s9.run_step9(d / "run", d / "o9", obs, log=lambda *a: None)
                v = r["stations"][match[0]["name"]]
                check("9. 19 hours a day: the DTR row is no record (None), not 'not met'",
                      v["rows"]["dtr"] is None and v["dtr_obs"] == [None] * 12, f"{v['rows']['dtr']}")
            except RuntimeWarning as e:
                check("9. 19 hours a day: no 'Mean of empty slice'", False, str(e))


def main():
    for t in (t1, t2, t3, t4, t5, t6, t7, t8):
        t()
    print(f"test_step9: {len(FAILS)} failed")
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
