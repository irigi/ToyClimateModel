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


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f()
            print("ok", n)
