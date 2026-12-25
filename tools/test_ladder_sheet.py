#!/usr/bin/env python3
"""Self-test of tools/ladder_sheet.py on made-up numbers: python tools/test_ladder_sheet.py"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import ladder_sheet as ls  # noqa: E402
import numpy as np  # noqa: E402
import surface_heat_split as shs  # noqa: E402


def test_readings():
    assert [ls.reading(x) for x in (-0.01, 0.0, 0.249, 0.25, 0.749, 0.75, 1.25, 1.251)] == [
        "the opposite of the prediction", "the air makes up most of it", "the air makes up most of it", "the air makes up part of it",
        "the air makes up part of it", "the air hardly resists: about as predicted", "the air hardly resists: about as predicted", "more than predicted: the air strengthens it"]
    v = ls.verdict
    assert [v("olr", c, 1.0) for c in (1.0, -1.5, 2.0, -2.1)] == ["within the range", "marginal", "marginal", "FINDING"]
    assert v("rain globe", 1.1, 1.0) == "FINDING" and v("olr", 9, None) == "range not known"  # a predicted row counts beyond one range


def test_shapley():
    v = {c: 5 + 2 * c[0] - 3 * c[1] + 7 * c[2] + 4 * c[0] * c[1] for c in ls.COMBOS}
    s = ls.shapley(v)
    assert np.allclose(s, (4, -1, 7)) and np.isclose(s.sum(), v[1, 1, 1] - v[0, 0, 0])


def state():
    ts = np.array([285.0, 300.0, 285.0, 290.0])
    d, u, ps = np.array([2.0, 1.0, -2.0, 0.5]), np.array([10.0, 6.0, 12.0, 25.0]), np.full(4, 101325.0)
    qs = shs.SALT * shs.qsat(ts, ps)
    return ts, qs, ts - d, 0.8 * qs, u, ps


def test_there_and_back():
    """The lowest level found from the 2 m and 10 m values gives those values back, with both laws."""
    ts, qs, thl, ql, ul, ps = state()
    for law in ("momentum", "smooth"):
        h, e, _, il, za, z0, z0h, z0q = ls.bulk(ts, qs, thl, ql, ul, ps, law)
        th2 = ts + (thl - ts) * ls.share(2.0, za, z0h, il, shs.psi_h)
        q2 = qs + (ql - qs) * ls.share(2.0, za, z0q, il, shs.psi_h)
        u10 = ul * ls.share(10.0, za, z0, il, shs.psi_m)
        a, b, c, _, back = ls.lowest(ts, qs, th2 - ls.G * 2 / ls.CP, q2, u10, ps, law)
        assert np.allclose(a, thl, atol=0.03) and np.allclose(b, ql, rtol=3e-3) and np.allclose(c, ul, rtol=5e-3), (law, a - thl, b / ql, c / ul)
        assert np.allclose(back[1], e, rtol=0.01) and np.allclose(back[0], h, rtol=0.02, atol=0.3)


def test_same_law_as_the_reference_tool():
    """Present law: as surface_heat_split.model_law; the smooth law lowers both and leaves u* alone."""
    ts, qs, thl, ql, ul, ps = state()
    now, new = (ls.bulk(ts, qs, thl, ql, ul, ps, x) for x in ("momentum", "smooth"))
    il, za, z0 = now[3], now[4], now[5]
    ta = ts + (thl - ts) * ls.share(2.0, za, z0, il, shs.psi_h) - ls.G * 2 / ls.CP
    q2, u10 = qs + (ql - qs) * ls.share(2.0, za, z0, il, shs.psi_h), ul * ls.share(10.0, za, z0, il, shs.psi_m)
    m = shs.model_law(ts, ta, q2, u10, ps)
    assert np.allclose(m["le"], now[1], rtol=0.01) and np.allclose(m["h"], now[0], rtol=0.02, atol=0.3), (m["le"], now[1])
    assert (new[1] < now[1]).all() and np.allclose(new[2], now[2], rtol=0) and (abs(new[0]) < abs(now[0])).all()


def test_joined_control():
    p = [{"years": [y], "commit": "c", "A": {"x": [ok, str(y)]}, "gate rows": {"g": ok is True}, "rows": {"r": float(y)}} for y, ok in ((8, True), (9, None))]
    j = ls.joined(p)
    assert j["rows"]["r"] == 8.5 and j["A"]["x"] == [None, "8 and 9"] and not j["gate rows"]["g"] and ls.joined(p[:1]) is p[0]


def test_mean_maps_not_mean_rows():
    """A control in two folders: rows that are not linear in the maps come from the mean of the maps; the same folder twice changes nothing."""
    p = ls.STEP1
    if not p.exists():
        return print("   step 1 not here, skipped")
    r = ls.Run(p)
    one, two = ls.common(r), ls.common(ls.Both([r, r]))
    assert one.keys() == two.keys() and all(abs(one[k] - two[k]) < 1e-9 * max(1, abs(one[k])) for k in one)


def test_snow_readings():
    f = ls.reading_snow
    assert f("open land N of 50N", 3.8) == f("open land N of 50N", -3.0) == "not to be told from the weather"
    assert f("open land N of 50N", 4.0) == "the air hardly resists: about as predicted" and f("Antarctica", -1) == "the opposite of the prediction"
    assert f("Greenland", 7.5) == "the air makes up part of it" and f("all land", 9) == "not read by r"
    assert ls.verdict("skin", 1.5, 1.0, {"skin"}) == "FINDING" and ls.verdict("rain globe", 1.5, 1.0, set()) == "marginal"


def test_snow_end():
    days = np.arange(5, 366, 5.0)
    cover = np.interp(days, [0, 60, 110, 160, 300, 365], [0.8, 0.8, 0.8, 0, 0, 0.8])  # half of February's (0.4) on day 135
    assert abs(ls.snow_end(cover, days) - 135) < 1e-6 and np.isnan(ls.snow_end(np.ones(73), days))


def test_snow_areas():
    """The areas of tools/snow_roughness.py: 49, 634, 65, 285 and 1994 cells (its output on step 1's year)."""
    if not ls.SNOW_MAPS[0].exists():
        return print("   maps not here, skipped")
    a, north, coast = ls.snow_areas()
    assert [int(a[k].sum()) for k in ls.AREAS] == [49, 634, 65, 285, 1994] and north.sum() == 429
    assert not any((coast[k] & a["all land"]).any() for k in coast) and not (a["Greenland"] & north).any()


def tables(gap=0.0, offset=0.0):
    """A run of ten days that continues another; its first row is half a day after its start. Rain 3 a day, evaporation 2."""
    t0, t1 = np.arange(0, 101.0, 5), np.concatenate([[100.5], np.arange(101.0, 111)])
    f = lambda t, o=0.0: {"time_s": t * 86400, "cum_precip": 3 * t + o, "cum_evap": 2 * t + o}  # noqa: E731
    return f(t0 - gap), f(t1, offset)


def test_window_starts_before_the_first_row():
    before, run = tables()
    a, b = ls.running(run, 100.0, before), ls.running(run, 110.0)
    assert np.isclose((b["cum_precip"] - a["cum_precip"]) / 10, 3) and np.isclose((b["cum_evap"] - a["cum_evap"]) / 10, 2)
    lost = (np.interp(110, run["time_s"] / 86400, run["cum_precip"]) - np.interp(100, run["time_s"] / 86400, run["cum_precip"])) / 10
    assert np.isclose(lost, 2.85)  # the fault of the first version: half a day gone, still divided by the whole window
    assert np.isclose(ls.running(run, 103.25)["cum_precip"], 3 * 103.25)


def test_no_silent_extrapolation():
    ok = tables()
    for run, day, before in ((ok[1], 100.0, None), (ok[1], 110.1, ok[0]), (ok[1], 99.0, ok[0]), (ok[1], 100.0, tables(gap=1.0)[0]),
                             (tables(offset=-300.0)[1], 100.0, ok[0]), (tables(offset=5.0)[1], 100.0, ok[0])):
        try:
            ls.running(run, day, before)
        except SystemExit:
            continue
        raise AssertionError("not refused")


def test_control_year():
    """totals() itself on the saved control: 3.3989 mm/day of rain, not 3.3947 (first half day lost). Parts of the sea's heat add up."""
    p = ls.ROOT / "out/q141/year"
    if not p.exists():
        return print("   control year not here, skipped")
    r = ls.Run(p)
    t, h = ls.totals(r), ls.heat(r)
    for k, v in (("rain globe", 3.39893), ("evaporation globe", 3.39919), ("net top", 2.66182), ("net surface", 2.65963)):
        assert abs(t[k] - v) < 2e-5 * max(1, abs(v)), (k, t[k])
    assert abs(h["SW sea"] + h["LW sea"] + h["melt sea"] - h["LE sea"] - h["H sea"] - h["net sea"]) < 1e-6
    assert abs(h["SW sea"] / ls.gm(r.get("rsds"), ls.shs.classes(r.name)["sea"]) - 0.93) < 0.04  # the sea keeps most of the sunlight


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f()
            print("ok", n)
