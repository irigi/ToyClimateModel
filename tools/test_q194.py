"""Tests of tools/q194_sampling.py on synthetic data (question 194; written before the coupled year was scored).

1. All four cells land: C equals P exactly. No cell above 0.5 (also exactly 0.5): C equals P.
2. A mixed case equals a hand calculation; a weighted land cell far away takes all the weight, however small.
3. The four cells and weights: a linear field is reproduced, the longitude wraps, both poles clamp.
4. The verdict: "worse" comes first; every condition of "better" is needed; the limits are inclusive.
5. End to end on a synthetic run (hourly maps in half precision, station series, ISD file): step 0 passes and fails when the
   station series is shifted; the diurnal ranges of P and C equal the hand calculation.
6. `summarise` gives D, n, B and N of a hand-made table.

Usage: .venv/bin/python tools/test_q194.py
"""
import json
import math
import pathlib
import sys
import tempfile

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import q194_sampling as q  # noqa: E402

FAILS = []


def check(name, ok, detail=""):
    print(("ok   " if ok else "FAIL ") + name + (f"  ({detail})" if detail else ""))
    if not ok:
        FAILS.append(name)


w = np.array([0.1, 0.2, 0.3, 0.4])
check("1 all land: C = P", np.allclose(q.land_weights(w, [1, 1, 1, 1]), w, rtol=0, atol=1e-15))
check("1 no land: C = P", np.array_equal(q.land_weights(w, [0, 0.2, 0.5, 0.49]), w))
c = q.land_weights(w, [0.9, 0.5, 0.0, 0.6])
check("2 mixed, by hand", np.allclose(c, [0.2, 0, 0, 0.8]) and abs(c @ [10, 99, 99, 20] - 18) < 1e-12)
check("2 a tiny weight still counts", np.allclose(q.land_weights([0.001, 0.999, 0, 0], [1, 0, 1, 1]), [1, 0, 0, 0]))
check("2 land at zero weight only: C = P", np.array_equal(q.land_weights([1.0, 0, 0, 0], [0, 1, 1, 1]), [1, 0, 0, 0]))

lat = np.radians([75.0, 45.0, 15.0, -15.0, -45.0, -75.0])
F = np.degrees(lat)[:, None] + 0.1 * np.arange(8) * 45.0
p, ww = q.cells(lat, 8, 20.0, 100.0)
check("3 linear field", abs(sum(a * F[c] for a, c in zip(ww, p)) - 30.0) < 1e-9 and abs(ww.sum() - 1) < 1e-15)
p, ww = q.cells(lat, 8, 0.0, 350.0)
check("3 longitude wraps", {k for _, k in p} == {7, 0} and abs(ww[0] + ww[2] - 10 / 45) < 1e-12)
check("3 poles clamp", q.cells(lat, 8, 90.0, 0.0)[0][0] == (0, 0) and q.cells(lat, 8, -90.0, 0.0)[0][0] == (5, 0)
      and q.cells(lat, 8, -90.0, 0.0)[1][0] == 1.0)

V = q.verdict
check("4 better, limits inclusive", V(-0.3, 8, -2.0, -1.0, 4, 4, 13, 13) == "better")
check("4 each condition of better is needed", all(x == "no different" for x in (
    V(-0.29, 8, -2, -1, 4, 4, 13, 13), V(-0.5, 7, -2, -1, 4, 4, 13, 13), V(-0.5, 9, -1, 1, 4, 4, 13, 13),
    V(-0.5, 9, -1, 1.5, 4, 4, 13, 13))))
check("4 worse comes first", all(x == "worse" for x in (
    V(0.3, 0, -2, -1, 4, 4, 13, 13), V(-1, 10, -2, -1, 4, 3, 13, 13), V(-1, 10, -2, -1, 4, 5, 13, 12))))


def synthetic(run, isd, shift=0.0):
    """One year, a station between two rows and columns: land cells have a 12 K diurnal range, sea cells 2 K."""
    n, year = 8766, 365.25 * 86400.0
    hours = np.arange(1, n + 1, dtype=float)
    s = {"name": "x", "lat": 0.0, "lon": 22.5, "half": "score", "koppen": "Af", "isd_elev_m": 10.0}
    land = np.zeros((6, 8))
    land[2, 0], land[2, 1], land[3, 0] = 1.0, 0.3, 0.6  # three quarters of the weight; the fourth cell is sea
    lh = (hours + s["lon"] / 15.0) % 24.0
    wave = np.cos(2 * np.pi * (lh - 15.0) / 24.0)
    amp = np.where(land > 0.5, 6.0, 1.0)
    tas = 288.15 + amp[None] * wave[:, None, None]
    for v in ("tas", "uas", "vas", "time"):
        (run / "weather" / v).mkdir(parents=True)
    (run / "fields").mkdir()
    (run / "stations").mkdir()
    (run / "weather/weather.json").write_text(json.dumps({"fields": [
        {"name": "tas", "offset": 273.15, "scale": 1.0}, {"name": "uas", "offset": 0.0, "scale": 1.0},
        {"name": "vas", "offset": 0.0, "scale": 1.0}]}))
    wind = np.where(land > 0.5, 3.0, 8.0)[None] * np.ones((n, 1, 1))
    for a, b, step in ((0, 5000, "9"), (5000, n, "10")):  # step order is by number, not by text
        np.save(run / f"weather/tas/{step}.npy", (tas[a:b] - 273.15).astype(np.float16))
        np.save(run / f"weather/uas/{step}.npy", (0.6 * wind[a:b]).astype(np.float16))
        np.save(run / f"weather/vas/{step}.npy", (0.8 * wind[a:b]).astype(np.float16))
        np.save(run / f"weather/time/{step}.npy", hours[a:b] * 3600.0)
    np.save(run / "fields/land_0.npy", land)
    np.save(run / "fields/orog_0.npy", 100.0 * land)
    p, ww = q.cells(lat, 8, s["lat"], s["lon"])
    mix = {"tas": sum(a * tas[:, j, k] for a, (j, k) in zip(ww, p)) + shift,
           "sfcwind": sum(a * wind[:, j, k] for a, (j, k) in zip(ww, p))}
    for f in q.s9.NEEDED:
        np.save(run / f"stations/{f}.npy", mix.get(f, np.zeros(n))[:, None].astype(np.float32))
    np.save(run / "stations/time.npy", hours * 3600.0)
    (run / "stations/stations.json").write_text(json.dumps({"stations": [s], "fields": list(q.s9.NEEDED)}))
    (run / "meta.json").write_text(json.dumps({"grid": {"lat": list(lat), "nlat": 6, "nlon": 8}, "config": {},
                                               "calendar": {"year": year}}))
    return s


with tempfile.TemporaryDirectory() as t:
    t = pathlib.Path(t)
    keep = q.isd_stations.read_match
    try:
        s = synthetic(t / "a", t)
        q.isd_stations.read_match = lambda *a: [s]
        st, _ = q.load(t / "a")
        ok, worst = q.check(st)
        check("5 step 0 passes", ok, str(worst))
        x = st[0]
        wc = q.land_weights(x["w"], x["f"])
        # all four weights are 1/4 (0°, 22.5°E); P: two land and two sea cells; C: the two land cells
        dP, dC = q.model_dtr(x, x["tas4"] @ x["w"]), q.model_dtr(x, x["tas4"] @ wc)
        # hourly samples at 22.5°E fall half an hour off the peak and the trough: range x cos 7.5°
        k = math.cos(math.radians(7.5))
        check("5 P and C diurnal range by hand", np.nanmax(abs(dP - 7 * k)) < 0.03 and np.nanmax(abs(dC - 12 * k)) < 0.03,
              f"{np.nanmean(dP):.3f} {np.nanmean(dC):.3f}")
        check("5 wind: speed in the cell, then weighted", abs((x["wind4"] @ x["w"])[0] - 5.5) < 0.01
              and abs((x["wind4"] @ wc)[0] - 3.0) < 0.01)
        obs = {"dtr_monthly": [10.0] * 11 + [None], "wind95": 4.0, "table": [{"tas_C": 14.0}] * 12}
        r = q.station_stats(x, wc, obs, np.tile([19.0, 9.0], (12, 1)), np.zeros((12, 6, 8)))
        check("5 station statistics", abs(r["e_signed"] - (12 * k - 10)) < 0.03 and r["dtr_met"] and r["wind_met"]
              and abs(r["tas_bias"] - 1.0) < 0.05 and abs(r["e_tmax"] - (15 + 6 * k - 19)) < 0.03
              and abs(r["z_model"] - 80.0) < 1e-6 and abs(r["tas_bias"] - r["tas_bias_isd_height"]) < 1e-9, str(r["e_signed"]))
        s = synthetic(t / "b", t, shift=0.05)
        check("5 step 0 fails on a shifted series", not q.check(q.load(t / "b")[0])[0])
    finally:
        q.isd_stations.read_match = keep


def row(half, aff, p, c, met_p=False, met_c=False):
    f = lambda e, m: {"e_abs": abs(e), "e_signed": e, "dtr_met": m, "wind_met": True}  # noqa: E731
    return {"half": half, "affected": aff, "P": f(p, met_p), "C": f(c, met_c)}


z = q.summarise({"a": row("score", True, -5.0, -3.0, False, True), "b": row("fit", True, -4.0, -4.5),
                 "c": row("score", False, -3.0, -3.0, True, True), "d": row("fit", False, -2.0, -2.0)})
check("6 summary by hand", abs(z["D_K"] + 0.75) < 1e-12 and z["n"] == 1 and abs(z["B_P_K"] + 2.0) < 1e-12
      and abs(z["B_C_K"] + 1.25) < 1e-12 and (z["N_dtr_P"], z["N_dtr_C"], z["N_wind_C"]) == (1, 2, 2)
      and z["verdict"] == "no different", str(z))

print(f"{len(FAILS)} failed")
sys.exit(1 if FAILS else 0)
