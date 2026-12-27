#!/usr/bin/env python3
"""Self-test of tools/earth_smoothing.py on made-up numbers: python tools/test_earth_smoothing.py"""
import earth_smoothing as es  # first: it limits the threads
import numpy as np

ls = es.ls


def test_single_wave():
    """A rotational and a divergent wave of one l: all energy at that l, equal to the mean of (u2 + v2)/2."""
    a, lon = 6.371e6, np.radians(ls.LON)
    w = es.Winds(a)
    c = np.cos(np.radians(ls.LAT))
    for l, m in ((5, 2), (30, 7), (42, 42), (42, 1)):
        P, H = w.P[m][l][:, None], w.H[m][l][:, None]
        dx, dy = -m * P * np.sin(m * lon) / (a * c[:, None]), H * np.cos(m * lon) / (a * c[:, None])
        for u, v in ((-dy, dx), (dx, dy)):  # of a stream function, of a potential
            s = 10 / np.sqrt((ls.W * (u ** 2 + v ** 2)).sum())
            e = w(s * u, s * v)
            want = 0.5 * (ls.W * ((s * u) ** 2 + (s * v) ** 2)).sum()
            assert abs(e[l] - want) < 1e-9 * want and abs(e.sum() - want) < 1e-9 * want, (l, m, e[l], want)


def test_tail():
    l = np.arange(es.M + 1)
    rng = np.random.default_rng(1)
    E = np.zeros((12, es.M + 1))
    E[:, 1:] = l[1:] ** -3.0 * np.exp(0.01 * rng.standard_normal((12, es.M)))
    assert es.word(*es.tail(E)) == "neither"
    F = E.copy()
    F[:, 40:] *= 0.01
    assert es.word(*es.tail(F)) == "cut hard"
    F[:, 40:] *= 300
    assert es.word(*es.tail(F)) == "energy piles up"


def test_words():
    assert es.say(0.5, 1) == es.say(-1, 1, True) == "no change seen"
    assert es.say(-2, 1, True) == "better beyond the allowance" and es.say(2, 1, False) == "worse beyond the allowance"
    assert es.say(2, 1) == "higher beyond the allowance" and es.say(-2, 1) == "lower beyond the allowance"


def test_lost():
    d = {"time_s": np.array([1.0, 2, 3]) * 86400, "cum_diffusion_ke": np.array([0.0, 86400, 172800]) * 3}
    assert abs(es.lost(d, 1, 3, 1.5) - 2) < 1e-12


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f()
            print("ok", n)
