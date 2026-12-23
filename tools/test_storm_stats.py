"""Test of tools/storm_stats.py (owner, 2026-12-18): the storm statistics record.

RULE (written before the tool was run on a model run):

1. the basin rule puts known places in IBTrACS's basins (Appendix C), on both sides of each
   boundary;
2. a track's storm: genesis at its first point >= 34 kt, lifetime from there to its last point
   >= 34 kt, strongest wind, lowest pressure and the outer radius at the strongest wind; a
   track that never reaches 34 kt is no storm;
3. IBTrACS: only main tracks, only 00/06/12/18 UTC points, knots to m/s, n mi to km, USA_WIND
   before WMO_WIND, genesis year inside the asked years;
4. the model's listing: only drawn points make a storm; one track cut into two (a new track
   starting near where one ended, at once) is counted as cut, a distant one is not;
5. the pressure error against Knaff & Zehr's eq. 7: rank correlations by hand, one value per
   storm at its lowest pressure and as a median, tracks below 34 kt give no storm.

Usage: .venv/bin/python -I tools/test_storm_stats.py
Writes small fake files to a temporary directory; exits non-zero on a failure.
"""
import math
import pathlib
import sys
import tempfile

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import storm_stats as s  # noqa: E402

FAIL = []


def check(name, ok, detail=""):
    print(f"{'ok  ' if ok else 'FAIL'} {name} {detail}")
    if not ok:
        FAIL.append(name)


def test_basins():
    cases = [((25, -75), "NA"), ((15, -40), "NA"), ((12, -95), "EP"), ((15, -105), "EP"),
             ((22, -112), "EP"), ((25, -90), "NA"), ((10, -179.9), "EP"), ((10, 179.9), "WP"),
             ((15, 140), "WP"), ((15, 101), "WP"), ((15, 88), "NI"), ((15, 65), "NI"),
             ((15, 20), "NA"), ((-15, 80), "SI"), ((-15, 134), "SI"), ((-15, 136), "SP"),
             ((-15, -170), "SP"), ((-20, -100), "SP"), ((-20, -30), "SA"), ((-20, 5), "SA"),
             ((-20, 12), "SI")]
    bad = [(p, want, s.basin(*p)) for p, want in cases if s.basin(*p) != want]
    check("basin rule", not bad, str(bad))


def test_summarise():
    kt = s.KT
    # (t [h], lat, lon, wind, p, r0): reaches 34 kt at 12 h, peak 60 kt at 24 h, last >= 34 at 36 h
    pts = [(0, 10, 140, 25 * kt, 1005, np.nan), (6, 10.5, 139, 30 * kt, 1003, np.nan),
           (12, 11, 138, 35 * kt, 1000, 300), (18, 12, 137, 50 * kt, 990, 350),
           (24, 13, 136, 60 * kt, 980, 400), (30, 14, 135, 45 * kt, 985, 380),
           (36, 15, 134, 34 * kt, 995, 360), (42, 16, 133, 30 * kt, 1000, np.nan)]
    weak = [(0, 10, 140, 20 * kt, 1005, np.nan), (6, 11, 139, 33 * kt, 1002, np.nan)]
    out = s.summarise({1: pts, 2: weak})
    check("a track below 34 kt is no storm", len(out) == 1 and out[0]["id"] == 1)
    o = out[0]
    check("genesis at the first point >= 34 kt", (o["start_h"], o["genesis_lat"]) == (12, 11))
    check("lifetime from genesis to the last point >= 34 kt", o["lifetime_h"] == 24)
    check("strongest wind and where", math.isclose(o["vmax"], 60 * kt) and o["peak_lat"] == 13)
    check("lowest pressure, outer radius at the strongest wind",
          o["pmin"] == 980 and o["r0_peak_km"] == 400)
    check("basin of the genesis point", o["basin"] == "WP")


def fake_ibtracs(path):
    import netCDF4
    d = netCDF4.Dataset(path, "w")
    d.createDimension("storm", 3)
    d.createDimension("date_time", 6)
    d.createDimension("char2", 2)
    d.createDimension("char4", 4)

    def var(name, data, dtype="f4"):
        v = d.createVariable(name, dtype, ("storm", "date_time"), fill_value=-9999.0)
        v[:] = np.ma.masked_invalid(np.asarray(data, float))

    day0 = (np.datetime64("2001-08-01") - np.datetime64("1858-11-17")).astype(int)
    t = day0 + np.array([[0, 0.25, 0.375, 0.5, 0.75, 1.0]] * 3)  # 0, 6, 9 (off), 12, 18, 24 h
    t[2] += 365 * 30  # third storm far outside the years
    var("time", t, "f8")
    var("lat", [[12, 13, 13.5, 14, 15, 16]] * 3)
    var("lon", [[-40, -42, -43, -44, -46, -48]] * 3)
    # storm 0: USA winds; the off-synoptic point holds the largest wind (must be ignored)
    var("usa_wind", [[30, 40, 150, 70, np.nan, 35], [np.nan] * 6, [30, 40, 50, 60, 70, 40]])
    var("wmo_wind", [[np.nan] * 6, [30, 35, 40, 45, 40, 20], [np.nan] * 6])
    var("usa_pres", [[1005, 995, 900, 970, np.nan, 998], [np.nan] * 6, [1000] * 6])
    var("wmo_pres", [[np.nan] * 6, [1004, 1000, 995, 990, 995, 1008], [np.nan] * 6])
    var("usa_roci", [[100, 150, 150, 200, np.nan, 180], [np.nan] * 6, [np.nan] * 6])
    tt = d.createVariable("track_type", "S1", ("storm", "char4"))
    tt[:] = np.array([list("main"), list("main"), list("main")], dtype="S1")
    b = d.createVariable("basin", "S1", ("storm", "date_time", "char2"))
    b[:] = np.array([[list("NA")] * 6] * 3, dtype="S1")
    d.close()


def test_ibtracs(tmp):
    p = tmp / "ib.nc"
    fake_ibtracs(p)
    obs = s.read_ibtracs(p, (2001, 2001))
    check("storms inside the years only", len(obs) == 2, f"{len(obs)}")
    a = next(o for o in obs if not o["wmo_only"])
    check("off-synoptic points left out", math.isclose(a["vmax"], 70 * s.KT), f"{a['vmax']}")
    check("lifetime 0 to 24 h of the 34 kt points", a["start_h"] % 24 == 6 and
          a["lifetime_h"] == 18, f"{a['start_h']} {a['lifetime_h']}")
    check("n mi to km at the strongest wind", math.isclose(a["r0_peak_km"], 200 * s.NMI_KM))
    check("genesis month", a["month"] == 7)
    w = next(o for o in obs if o["wmo_only"])
    check("WMO winds where USA winds are missing", math.isclose(w["vmax"], 45 * s.KT) and
          w["pmin"] == 990)
    same, n = s.basin_agreement(p, (2001, 2001))
    check("basin agreement counts the first points", (same, n) == (3, 3), f"{same}/{n}")


def fake_points(path, rows, dt=900):
    head = ["# run = fake", f"# dt_s = {dt}", "# year_s = 31557600", "# span_s = 31536000",
            "# hours = 10", "# tracks = 3"]
    cols = ("id,step,month,lat,lon,drawn,favourable,born,vm,rm_km,r0_km,psl_hpa,"
            "psl_model_hpa,wind_model,pi,vi,eta,sea,shear,warm,zeta,zeta_up,pi_psl_hpa,r12_km,vm_track,tropical,hart_m,over,penv_hpa,end").split(",")
    with open(path, "w") as f:
        f.write("\n".join(head) + "\n" + ",".join(cols) + "\n")
        for r in rows:
            f.write(",".join(str(r.get(c, "" if c == "end" else 0)) for c in cols) + "\n")


def test_model(tmp):
    base = dict(month=7, sea=1.0, eta=5e-5, pi=60, vi=0.05, shear=5, psl_model_hpa=1000,
                wind_model=15, rm_km=50, r0_km=500, psl_hpa=990)
    rows = []
    # track 1: drawn from step 24 on (6-hourly: 24 steps of 900 s), reaching 25 m/s; undrawn
    # points carry the model's wind of 30 m/s (must not count)
    for k, (st, drawn, vm) in enumerate([(0, 0, 30), (24, 1, 18), (48, 1, 25), (72, 1, 20)]):
        rows.append(dict(base, id=1, step=st, lat=15 + k, lon=-40 - k, drawn=drawn,
                         born=int(drawn), vm=vm))
    # track 2 starts 6 h after track 1 ends, 120 km away: a cut
    rows.append(dict(base, id=2, step=96, lat=18.5, lon=-44, drawn=0, vm=12))
    # track 3 never drawn, strong model wind: no storm
    rows.append(dict(base, id=3, step=0, lat=-15, lon=80, drawn=0, vm=40, born=0))
    p = tmp / "points.csv"
    fake_points(p, rows)
    meta, rr, storms, years = s.model_storms(p)
    check("only drawn points make storms", [x["id"] for x in storms] == [1] and
          math.isclose(storms[0]["vmax"], 25), str([(x["id"], x["vmax"]) for x in storms]))
    check("model lifetime from the drawn points", storms[0]["lifetime_h"] == 6 * 2 * 1.0,
          f"{storms[0]['lifetime_h']}")
    check("one year", math.isclose(years, 31536000 / 31557600))
    per = s.persistence(meta, rr)
    check("a track cut into two is counted", per["cut"] == 1 and per["storm_tracks"] == 1,
          str(per))
    rows[4]["lat"] = -18.5  # far away: no cut
    fake_points(p, rows)
    meta, rr, _, _ = s.model_storms(p)
    check("a distant new track is no cut", s.persistence(meta, rr)["cut"] == 0)


def test_environment_other_grid(tmp):
    """A run on another grid than the reference gives no environment table, not a crash."""
    run = tmp / "run"
    (run / "climatology").mkdir(parents=True)
    (run / "meta.json").write_text('{"truncation": 21}')
    for k in ["tos", "u250", "v250", "u850", "v850"]:
        np.save(run / "climatology" / f"monthly_{k}.npy", np.full((12, 32, 64), 300.0))
    ref = tmp / "tos_t42.npy"
    np.save(ref, np.full((12, 64, 128), 300.0))
    check("another grid than the reference: no table", s.environment(run, ref, tmp) is None)


def test_pressure_checks(tmp):
    # Knaff & Zehr eq. 7 by hand: Vmax 100 kt, c 0, S 0.49, 20 deg, Penv 1010
    v = 100.0
    by_hand = 23.286 - 0.483 * v - (v / 24.254) ** 2 - 12.587 * 0.49 - 0.483 * 20 + 1010
    check("eq. 7 as printed", math.isclose(s.kz_mslp(v * s.KT, 0.0, 20, 1010, 0.49), by_hand))
    check("eq. 6 as printed", math.isclose(s.kz_rmax_km(v * s.KT, 25), 66.785 - 9.102))
    # two storms at 50 m/s, 15 deg, standing still: one at eq. 7's pressure, one 60 hPa deeper
    p7 = s.kz_mslp(50.0, 0.0, 15, 1010, 0.49)
    base = dict(month=7, sea=1.0, eta=5e-5, pi=60, vi=0.05, shear=5, psl_model_hpa=1000,
                wind_model=15, rm_km=20, r0_km=700, r12_km=190, penv_hpa=1010, drawn=1, born=1,
                lat=15, lon=140, vm=50)
    rows = []
    for sid, dp in [(1, 0.0), (2, -60.0)]:
        for k in range(3):
            rows.append(dict(base, id=sid, step=24 * k, psl_hpa=p7 + dp))
    rows.append(dict(base, id=1, step=96, drawn=0, psl_hpa=float("nan")))
    f = tmp / "kz.csv"
    fake_points(f, rows)
    meta, rs = s.read_points(f)
    text = "\n".join(s.pressure_checks(meta, rs))
    check("one of two storms inside Knaff & Zehr's band", "1 of 2 inside" in text, text)
    check("whole track longer than the drawn part", "the whole track" in text, text)


def test_errors(tmp):
    check("ranks share ties", list(s.ranks(np.array([3.0, 1.0, 3.0, 2.0]))) == [3.5, 1, 3.5, 2])
    rho, n = s.spearman([1, 2, 3, 4, 5, np.nan], [1, 8, 27, 64, 125, 0])
    check("a rising curve: 1, the missing pair left out", math.isclose(rho, 1.0) and n == 5)
    # classic hand case, 1 - 6 sum d^2 / (n (n^2 - 1)): d^2 = 0, 1, 1, 1, 1
    rho, _ = s.spearman([1, 2, 3, 4, 5], [1, 3, 2, 5, 4])
    check("Spearman by hand", math.isclose(rho, 1 - 6 * 4 / 120), f"{rho}")
    # x and y follow z only: the partial correlation is far below the plain one
    rng = np.random.default_rng(1)
    z = rng.normal(size=4000)
    x, y = z + rng.normal(size=4000), z + rng.normal(size=4000)
    check("the partial correlation removes the third", s.spearman(x, y)[0] > 0.4 and
          abs(s.spearman(x, y, z)[0]) < 0.06, f"{s.spearman(x, y, z)}")
    # two storms of three points, standing still at 50 m/s and 15 deg: errors -10 and -60 hPa
    p7 = s.kz_mslp(50.0, 0.0, 15, 1010, 0.49)
    base = dict(month=7, sea=1.0, rm_km=20, r0_km=700, r12_km=190, penv_hpa=1010, drawn=1,
                lat=15, lon=140, vm=50, tropical=1)
    rows = [dict(base, id=i, step=24 * k, psl_hpa=p7 + dp - k)
            for i, dp in [(1, -10.0), (2, -60.0)] for k in range(3)]
    rows.append(dict(base, id=3, step=0, vm=12, tropical=0.5, psl_hpa=1005))  # drawn, no storm
    f = tmp / "err.csv"
    fake_points(f, rows)
    pts = s.error_points(*s.read_points(f))
    low, med = s.storm_level(pts)
    check("errors against eq. 7", np.allclose([p["err"] for p in low], [-12, -62], atol=1e-6))
    check("storm medians", np.allclose([m["err"] for m in med], [-11, -61], atol=1e-6))
    check("a drawn track below 34 kt gives points, no storm", len(pts) == 7 and len(low) == 2)
    check("ratio to eq. 6", math.isclose(pts[0]["rm_ratio"], 20 / s.kz_rmax_km(50, 15)))


def main():
    test_basins()
    test_summarise()
    with tempfile.TemporaryDirectory() as t:
        tmp = pathlib.Path(t)
        test_ibtracs(tmp)
        test_model(tmp)
        test_environment_other_grid(tmp)
        test_pressure_checks(tmp)
        test_errors(tmp)
    print(f"{len(FAIL)} failed" if FAIL else "all ok")
    sys.exit(1 if FAIL else 0)


if __name__ == "__main__":
    main()
