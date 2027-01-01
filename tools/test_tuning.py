#!/usr/bin/env python3
"""Tests of tools/tuning_screen.py and tools/tuning_score.py: S5 to S11 of docs/plans/earth-tuning-screen.md (limits written there first).

    P=/home/blue-whale/Projects/ToyClimateModel/.venv/bin/python
    $P -I tools/test_tuning.py                 # S8, S9 and the sets, on made-up input
    $P -I tools/test_tuning.py --data EXE      # and S5, S6, S7, S10, S11 on saved runs; EXE knows r_liquid. One thread.

On saved Earth states only the run's own set and today's constants are computed (order of 2026-12-29: no candidate is seen early).
"""
import json
import pathlib
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import tuning_score as ts  # noqa: E402  first: it limits the threads
import numpy as np  # noqa: E402

import tuning_offset as o  # noqa: E402
import tuning_screen as t  # noqa: E402

MAIN = pathlib.Path("/home/blue-whale/Projects/ToyClimateModel")
LADDER = MAIN.parent / "tcm-wt-maps/out/ladder"
OWN = dict(zip(t.pd.KEYS, t.q53.DEFAULTS_X81)) | {"r_liquid": 10.0}


def s8():
    s = [1.05, 2.76, 1.98, 3.99, 1.54]
    assert round(ts.capped(s), 3) == 1.755 and max(s) == 3.99
    E = {f"E{i}": 1.0 for i in range(1, 9)}
    j, rest = ts.totals(E, s)
    assert rest == 7.0 and abs(j - rest - ts.capped(s) ** 2) < 1e-12  # E4 is no part of either
    assert ts.capped([0.5] * 5) == 0.5 and ts.capped([9] * 5) == 2.0


def row(name, J, allowed=True, d_sw=-1.0, **k):
    return {"name": name, "J": J, "allowed": allowed, "d_sw": d_sw, "knobs": OWN | k}


def s9():
    own = row("own", 10.0)
    names = lambda r: [n for n, _ in t.choose(r, own)]  # noqa: E731
    far = [row("a", 5.0, r_liquid=13.0), row("b", 6.0, r_liquid=8.5), row("c", 7.0, r_liquid=10.5), row("d", 8.0, r_liquid=12.0)]
    assert names(far) == ["a", "b", "c"]  # enough sets: the two lowest, then the nearest that is better than set 0
    assert names(far[:1]) == ["a"] and names(far[:2]) == ["a", "b"]  # too few: nothing is filled up (the nearest is picked already)
    assert names([e | {"allowed": False} for e in far]) == []
    close = [row("a", 5.0, r_liquid=13.0), row("a2", 5.1, r_liquid=13.2), row("b", 6.0, r_liquid=8.5)]
    assert names(close) == ["a", "b"]  # 0.2 of 6 um is 0.033 of the range
    log = [row("a", 5.0, water_max=2e-4), row("a2", 5.1, water_max=2.1e-4), row("b", 6.0, water_max=2.3e-4)]
    assert names(log)[:2] == ["a", "b"]  # in log: 0.021 and 0.061 of the range
    worse = [row("a", 11.0, r_liquid=13.0), row("b", 12.0, r_liquid=10.5)]
    assert names(worse) == ["a", "b"]  # none better than set 0: the two lowest J stay, no third
    held = [row("a", 5.0), row("b", 6.0, conv_max=0.8)]
    assert names(held) == ["a"]  # a held constant does not make two sets different
    # round 2: the start run is the reference, not the screened candidate
    start = {"J": 8.5, "knobs": OWN | {"r_liquid": 11.9}}
    assert [n for n, _ in t.choose(far, start)] == ["a", "b", "d"] and [n for n, _ in t.choose(far, start | {"J": 6.5})] == ["a", "b"]
    info = t.smallest_cloud_error([row("a", 5.0), row("b", 6.0, d_sw=0.2), row("c", 7.0, allowed=False, d_sw=0.1)])
    assert info["all sets"] == ("c", 0.1, 7.0, 3, 3) and info["allowed sets"] == ("b", 0.2, 6.0, 2, 2)


def sets():
    c = t.candidates(OWN)
    assert len(c) == 1024 and c == t.candidates(OWN)
    for k in t.KEYS:
        u = np.sort([t.scaled(k, x[k]) for x in c.values()])
        if k in t.TURNED:
            assert (np.floor(u * 1024) == np.arange(1024)).all(), k  # one value in every 1/1024 of the range
        else:
            assert {x[k] for x in c.values()} == {OWN[k]}
    s = t.singles(OWN)
    assert len(s) == 16
    for n, x in s.items():
        k, word = n.split()
        assert [q for q in t.KEYS if x[q] != OWN[q]] == [k], n
        d = t.scaled(k, x[k]) - t.scaled(k, OWN[k])
        assert 0 < d * (1 if word == "up" else -1) <= 0.1 + 1e-12 and -1e-12 <= t.scaled(k, x[k]) <= 1 + 1e-12


def chance():
    assert ts.beyond_chance(10.0, 8.5, [9.3, 10.7], [8.4, 8.6]) == (-1.5, 10.7 - 9.3, True)
    assert not ts.beyond_chance(10.0, 8.7, [9.3, 10.7], [8.4, 8.6])[2]


def sun_place():
    """At 0 h UTC the sun stands over the date line all year, within the equation of time (16.5 min = 4.1 degrees, counted from day 0)."""
    orb = {"eccentricity": 0.0167, "obliquity": 23.44, "perihelion_longitude": 282.9, "start_solar_longitude": 280.0, "substellar_lon": 180.0, "year": 31557600.0, "instellation": 1361.0}
    d = np.array([np.degrees(t.sun(orb, 7.292e-05, 86400.0 * n)[2]) for n in range(0, 366)])
    solar = 86401.37142171594  # the model's own solar day is 1.4 s longer than 86400 s: taken out
    off = (d - 180 - 360 * np.arange(366) * (solar - 86400) / 86400 + 180) % 360 - 180
    assert abs(off).max() < 5.0 and off.max() - off.min() > 5.0, (off.min(), off.max())


def run_row(shape=True, n1=True, fixer=True, net=1.0):
    E = {f"E{i}": 1.0 for i in range(1, 9)}
    year = {"J": 1.0, "J_without_C": 1.0, "C": 1.0, "E": E, "net_exact": net}
    return {"run": "A", "J": 1.0, "J_without_C": 1.0, "C": 1.0, "n1": n1, "energy": {"net_exact": net}, "driest": {"rain": 100.0, "humidity": 0.3},
            "sound": [{"fixer": [True, ""]}, {"fixer": [fixer, ""]}], "years": [year, year],
            "p5": {"E": E, "p5_pass": [True] * 19, "filters": {"cover": True}, "p4": {"shape": shape, "sw_cre": -50.0, "lw_cre": 25.0}, "bands": {}}}


def lost_rows():
    a = run_row()
    assert ts.compare(a, run_row())[1] == []
    assert ts.compare(a, run_row(shape=False, n1=False, fixer=False))[1] == ["cloud maxima and minima by latitude", "N1", "sound run: fixer"]
    assert ts.compare(a, run_row(fixer=None))[1] == ["sound run: fixer (not known)"]
    wet = lambda q: run_row() | {"driest": {"rain": 200.0, "humidity": q}}  # noqa: E731
    assert ts.compare(wet(0.348), wet(0.36))[1] == ["driest land, humidity (the reference does not keep it either)"]
    assert ts.compare(wet(0.348), wet(0.347))[1] == [] and ts.compare(wet(0.34), wet(0.348))[1] == ["driest land, humidity"]
    for n, lim in ((2, 0.347 + 0.006809 / 2**0.5), (3, 0.347 + 0.006809 / 3**0.5)):  # question 450: the allowance, at T42 alone
        def many(q, t=42):
            r = wet(q) | {"pieces": ["y"] * n}
            return r | {"p5": r["p5"] | {"truncation": t}}
        assert abs(ts.dry_humidity(n) - lim) < 1e-12
        assert ts.compare(many(0.34), many(lim - 1e-7))[1] == [] and ts.compare(many(0.34), many(lim + 1e-7))[1] == ["driest land, humidity"]
        assert ts.compare(many(0.34, 21), many(lim - 1e-7, 21))[1] == ["driest land, humidity"]
    # rain: both wordings, whichever the switch has; T21 and single folders keep 210
    was = ts.RAIN_ALLOWANCE
    try:
        for on in (False, True):
            ts.RAIN_ALLOWANCE = on
            for n in (2, 3):
                rain = lambda q, t=42, n=n: run_row() | {"pieces": ["y"] * n, "p5": run_row()["p5"] | {"truncation": t}, "driest": {"rain": q, "humidity": 0.3}}  # noqa: E731
                lim = 210 + (31.637033 / n**0.5 if on else 0)
                assert ts.compare(rain(200.0), rain(lim))[1] == [] and ts.compare(rain(200.0), rain(lim + 1e-6))[1] == ["driest land, rain"]
                assert ts.compare(rain(200.0, 21), rain(210.0, 21))[1] == [] and ts.compare(rain(200.0, 21), rain(210.1, 21))[1] == ["driest land, rain"]
            one = lambda q: run_row() | {"driest": {"rain": q, "humidity": 0.3}}  # noqa: E731
            assert ts.compare(one(200.0), one(210.1))[1] == ["driest land, rain"]
    finally:
        ts.RAIN_ALLOWANCE = was
    old = {"name": "own", "E": {"E1": 1.0, "E2": 1.0}, "sw_cre": -50.0, "lw_cre": 25.0, "net_exact": 1.0, "bands": {}}
    f = ts.foretold(a, run_row(net=2.0), {"run": "A", "sets": [old, old | {"name": "x1", "net_exact": 1.5}]}, "x1")
    assert ("exact net", 0.5, 1.0) in f


def spec_of(run, exe):
    c = run.meta["config"]
    r = {k: v for k, v in c["physics"]["radiation"].items() if k != "scheme"}
    return {"exe": str(exe), "knobs": "".join(f"{k} = {json.dumps(v)}\n" for k, v in r.items()), "spectrum": c["system"]["star"]["spectrum"], "t_eff": 5772.0}


def s5():
    run = t.Run(MAIN / "out/q53/t42_base_both")
    old = json.loads((MAIN / "out/q53/screen.json").read_text())
    en = json.loads((MAIN / "out/q53/score/energy_t42_base_both.json").read_text())
    score = {"p5": json.loads((MAIN / "out/q53/score/score_base.json").read_text())["base_both"],
             "energy": {"d_sw": en["global"]["cre_sw"], "d_sw_trop": en["bands"]["20S-20N"]["mean"]["cre_sw"]}}
    own = t.own_set(run, dict(zip(t.pd.KEYS, t.q53.PRESENT)))
    spec = spec_of(run, MAIN / "out/q53/toyclim") | {"water": False}
    assert not t.knows_droplets(spec)  # the old program is recognised
    steps = [int(f.stem.split("_")[-1]) for x, f in run.snaps("cl") if run.year <= x < 2 * run.year][::2]
    rows = t.results(run, score, ["own", "x81"], [own, OWN], t.gather(run, [own, OWN], spec, steps, 8, 1))
    worst = 0.0
    for e in rows:
        was = next(x for x in old["sets"] if x["name"] == e["name"])
        assert all(abs(was["knobs"][k] - e["knobs"][k]) < 1e-9 for k in t.pd.KEYS)
        for k in ("sw_cre", "lw_cre", "net_toa", "p_est", "cover", "d_sw", "albedo", "olr"):
            worst = max(worst, abs(e[k] - was[k]))
        worst = max([worst] + [abs(e["E"][k] - was["E"][k]) for k in ("E1", "E2", "E3", "E5")] + [abs(a - b) for a, b in zip(e["zonal_cover"], was["zonal_cover"])])
    print(f"  S5: largest difference {worst:.1e} (limit 1e-6)")
    assert worst <= 1e-6


def on_3a(exe):
    """S10, then S6 and S7 on year 8 of step 3a, its own set only."""
    path = LADDER / "rain/cam3/years"
    r = ts.score([path])
    print(f"  S10: J {r['J']:.2f}, without C {r['J_without_C']:.2f}, E4n {r['E4n']:.2f}, exact {r['energy']['net_exact']:+.2f}, maps {r['energy']['net_maps']:+.2f}")
    made = [x["made energy within +-0.10 W m-2"] for x in r["sound"]]
    print(f"  3a, made energy {made}")
    assert (round(r["J_without_C"], 1), round(r["J"], 1), round(r["E4n"], 2), round(r["energy"]["net_exact"], 2), round(r["energy"]["net_maps"], 2)) == (13.9, 17.0, 3.99, 2.70, 3.02)
    run = t.Run(path)
    own = t.own_set(run)
    assert own == OWN
    spec = spec_of(run, exe) | {"water": True}
    assert t.knows_droplets(spec)
    start = 7 * run.year
    for s in (244800, 252960, 261600, 272160):  # the sun in four seasons: clear sky over open sea against the saved flux (one step earlier)
        lons = np.arange(0, 128, 8)
        a, mu = t.air(run, s, lons), t.zenith(run, (s - 1) * run.dt, lons)
        sea = (a["land"] == 0) & (a["sic"] == 0)
        d = o.fluxes(a, [np.full(a["n"], 0.06)] * 2, mu[0].ravel(), mu[1].ravel(), None, spec) - o.field(run, "asr_cs", s, lons)[0]
        assert abs(d[sea]).max() < 0.5, (s, abs(d[sea]).max())
    steps = [int(f.stem.split("_")[-1]) for x, f in run.snaps("cl") if start <= x < start + run.year][::2]
    tot = t.gather(run, [own, own], spec, steps[::12], 8, 1)
    a, b = t.results(run, r, ["own", "own"], [own, own], tot)
    assert a == b, "S6"
    assert all(abs(a[k] - r["p5"]["p4"][k]) < 1e-12 for k in ("net_toa", "sw_cre", "lw_cre", "olr")) and a["p_est"] == r["p5"]["precip"]
    assert abs(a["J"] - r["J"]) < 1e-9 and a["net_exact"] == r["energy"]["net_exact"] and a["d_sw"] == r["energy"]["d_sw"]
    better = r | {"energy": r["energy"] | {"d_sw": 0.5 * r["energy"]["d_sw"]}}  # a start run with half the error: H2 is read against it
    assert a["h2"] and not t.results(run, r, ["own", "own"], [own, own], tot, better)[0]["h2"]
    assert a["s"] == r["e4n"]["s"], "S7: ratio 1"
    d = {x: tot["water"][0][j, i] / tot["water_saved"][j, i] - 1 for i, x in enumerate(t.sea_weights(run)[0]) for j in [int(x[1] == "band")]}
    lost = [f"{r}, {a} {v:+.3f}" for (r, a), v in d.items() if abs(v) > 0.05]
    print("  S6: no change at all; S7 as written, all 15 areas within 0.05: " + ("MISSED: " + "; ".join(lost) if lost else "holds"))
    assert all(abs(v) <= 0.05 for (_, a), v in d.items() if a == "clear")  # question 412: S7 stays missed; the five areas in J must hold


def shared_maps(tmp, runs):
    """Links to the runs with the maps both hold: year 9 of step 1 was run with two more (tauu_sea, tauv_sea)."""
    info = [json.loads((r / "climatology/sums.json").read_text()) for r in runs]
    keep = [m for m in info[0]["maps"] if all(m in i["maps"] for i in info)]
    out = []
    for r, i in zip(runs, info):
        d = pathlib.Path(tmp) / r.name
        (d / "climatology").mkdir(parents=True)
        for f in r.iterdir():
            if f.name != "climatology":
                (d / f.name).symlink_to(f)
        for f in (r / "climatology").iterdir():
            if f.name != "sums.json":
                (d / "climatology" / f.name).symlink_to(f)
        (d / "climatology/sums.json").write_text(json.dumps(i | {"maps": keep}))
        out.append(d)
    return out


def s11():
    p = [LADDER / "sea/years", LADDER / "sea/year9"]
    with tempfile.TemporaryDirectory() as tmp:
        try:
            ts.join(pathlib.Path(tmp) / "unlike", p)
        except SystemExit:
            pass
        else:
            raise AssertionError("pieces with different maps were joined")
        p = shared_maps(tmp, p)
        out = ts.join(pathlib.Path(tmp) / "joined", p)
        n = [int(json.loads((x / "climatology/sums.json").read_text())["count"]) for x in p]
        maps = sorted(f.name for f in (out / "climatology").glob("mean_*.npy"))
        for f in maps:
            a, b, c = (np.load(x / "climatology" / f).astype(float) for x in (*p, out))
            hand = (n[0] * a + n[1] * b) / sum(n)
            # equal to the rounding of the saved 4-byte means (a mean near zero is made of larger numbers)
            size = np.maximum(np.maximum(abs(a), abs(b)), abs(c))
            assert ((abs(hand - c) <= 2**-22 * size) | (np.isnan(hand) & np.isnan(c))).all(), f
        steps = sorted(int(f.stem.split("_")[1]) for f in (out / "fields").glob("cl_[0-9]*.npy"))
        days = np.array(steps) * 900 / 86400
        first, second = ((days > a * 365.25) & (days <= (a + 1) * 365.25) for a in (7, 8))
        # 73 in each year on the 5-day beat; the last step of the last piece is saved too, that of the first (day 2922) left out
        assert first.sum() == 73 and second.sum() == 74 and days.min() >= 7 * 365.25 and len(steps) - len(set(steps)) == 0
        assert (out / "fields" / f"cl_{steps[0]:06d}.npy").exists()
        run = t.Run(out)  # the screen must find the hourly cover of a joined run, and the same as in its first piece
        assert np.array_equal(t.sunlit(run, 7 * run.year), t.sunlit(t.Run(p[0]), 7 * run.year))
        try:
            t.sunlit(run, 8.5 * run.year)
        except SystemExit:
            pass
        else:
            raise AssertionError("half a year of hours was taken for a year")
        e = ts.water(out)
        one = [ts.water(x)["s"] for x in p]
        assert all(min(q[k] for q in one) - 0.02 <= v <= max(q[k] for q in one) + 0.02 for k, v in e["s"].items())
        net = [ts.energy(x)["net_exact"] for x in (*p, out)]
        assert abs(net[2] - 0.5 * (net[0] + net[1])) < 0.02 and [round(x, 2) for x in net[:2]] == [3.35, 2.77]
        print(f"  S11: {len(maps)} maps equal, {first.sum()} + {second.sum()} snapshots, exact net {net[2]:+.2f} from {net[0]:+.2f} and {net[1]:+.2f}")
        try:
            ts.join(pathlib.Path(tmp) / "wrong", p[::-1])
        except SystemExit:
            pass
        else:
            raise AssertionError("pieces in the wrong order were joined")


if __name__ == "__main__":
    for f in (s8, s9, sets, chance, sun_place, lost_rows):
        f()
    print("S8, S9, sets, chance, sun, lost rows: ok")
    if "--data" in sys.argv:
        s5()
        s11()
        on_3a(pathlib.Path(sys.argv[sys.argv.index("--data") + 1]).resolve())
        print("S5, S6, S10, S11: ok; S7: see its line")
