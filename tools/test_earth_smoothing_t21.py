#!/usr/bin/env python3
"""Self-test of tools/earth_smoothing_t21.py on made-up numbers: python tools/test_earth_smoothing_t21.py"""
import earth_smoothing_t21 as t  # first: it limits the threads
import numpy as np


def test_regrid():
    """Area means: a constant stays, the global mean stays, missing values are left out, east stays east."""
    rng = np.random.default_rng(1)
    x = rng.random((2, 64, 128))
    w = t.wb.grid()[2]
    y = t.to_t21(x)
    assert np.allclose(t.to_t21(np.ones((64, 128))), 1) and np.allclose((y * t.W).sum((1, 2)), (x * w / w.sum()).sum((1, 2)))
    x[0, 10:12] = np.nan
    assert np.isfinite(t.to_t21(x)).all() and np.nanmax(t.to_t21(x)) <= 1
    z = np.zeros((64, 128))
    z[10, 40] = 1
    j, i = np.unravel_index(t.to_t21(z).argmax(), (32, 64))
    assert (j, i) == (5, 20)


def test_reference():
    """The regridded GPCP is that of the T21 file but for the way each was averaged."""
    a, b = t.REF["p"].mean(0), t.REF["pr"].mean(0)
    assert t.sc.wcorr(a, b, t.W) > 0.98 and abs(t.gm(a) / t.gm(b) - 1) < 0.02


def test_peak():
    z = 40 - 0.02 * (t.LAT - 37) ** 2
    v, at = t.peak(z, (t.LAT > 15) & (t.LAT < 70))
    assert abs(v - 40) < 0.05 and abs(at - 37) < 0.05


def test_words():
    lim = {k: {"allowance": 1.0} for k, *_ in t.ERRORS + t.VALUES}
    c = dict.fromkeys(lim, 0.0)
    assert t.summary(c, lim, [], [], []) == "NO CLEAR GAIN, NO CLEAR HARM"
    assert t.summary(c | {"rain land": 1.5}, lim, [], [], []).startswith("NO CLEAR")
    assert t.summary(c | {"rain land": 2.5}, lim, [], [], []).startswith("CLEAR HARM")
    assert t.summary(c | {"rain land": -2.5}, lim, [], [], []).startswith("CLEAR GAIN")
    assert t.summary(c | {"rain land": -2.5}, lim, ["x"], [], []).startswith("CLEAR GAIN AND")
    assert t.summary(c | dict.fromkeys(["rain land", "runoff", "LE wet", "net top"], 1.5), lim, [], [], []).startswith("CLEAR HARM")
    assert t.word("olr", -2, 1, False) == "**lower**" and "worse" in t.word("runoff", 2, 1, True)
    assert t.strong(-1, 0.1, -0.2) == "too strong" and t.strong(-1, 0.1, 3) == "undecided" and t.strong(-0.1, 0.1, 0) == "not too strong"


def test_spectrum():
    """One wave on the T21 grid: its energy comes out at its l."""
    old = t.es.M, t.ls.LAT
    t.es.M, t.ls.LAT = 21, t.LAT
    w = t.es.Winds(6.371e6)
    lon, c = np.radians(t.LON), np.cos(np.radians(t.LAT))[:, None]
    P, H = w.P[5][19][:, None], w.H[5][19][:, None]
    u, v = -H * np.cos(5 * lon) / c, -5 * P * np.sin(5 * lon) / c
    e = w(u, v)
    t.es.M, t.ls.LAT = old
    want = 0.5 * (t.W * (u ** 2 + v ** 2)).sum()
    assert abs(e[19] / want - 1) < 1e-9 and abs(e.sum() / want - 1) < 1e-9


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f()
            print("ok", n)
