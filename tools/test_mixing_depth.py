"""Self-tests of tools/mixing_depth.py on made-up numbers."""
import types

import mixing_depth as md
import numpy as np


def test_interp():
    nodes = np.array([[500.0, 400], [700, 800], [1000, 900]])
    x = np.log(nodes)
    p = np.array([[600.0, 850], [1100, 300]])
    assert np.allclose(md.interp(p, nodes, x), np.log([[600, 850], [1000, 400]]))
    assert np.allclose(md.interp(nodes, nodes, x), x)


def test_when():
    assert md.when(360, 1200) == (0, 0)
    assert md.when(26280, 1200) == (0, 11)  # day 365
    assert md.when(26298, 1200) == (0, 11)  # day 365.25, the end of year 1
    assert md.when(26640, 1200) == (1, 0)
    assert md.when(52560, 1200) == (1, 11)
    n = np.zeros((2, 12))
    for s in range(360, 52561, 360):
        n[md.when(s, 1200)] += 1
    assert n.min() >= 5 and n.sum() == 146


def test_words():
    assert md.word(0.6, 0.2, 1.5) == "yes"
    assert md.word(0.25, 0.2, 1.5) == "undecided"  # beyond the noise, but small
    assert md.word(-0.3, 0.2, 1.5) == "opposite"
    assert md.word(0.05, 0.1, 1.5) == "no"
    assert md.word(0.05, 0.4, 1.5) == "undecided"  # too noisy to say no
    assert md.word(0.6, 0.2, 1.5, False) == "undecided"


def test_pattern_and_verdict():
    assert md.pattern([1.45, 1.63, -0.94, -2.85]) == (True, True)  # T42
    assert md.pattern([1.45, 0.2, -0.94, -2.85]) == (False, True)
    assert md.pattern([1.45, 1.63, 1.0, -2.85]) == (True, False)
    assert [md.above(*w) for w in (("yes", "no"), ("yes", "opposite"), ("opposite", "no"), ("no", "no"), ("no", "undecided"))] == ["yes", "undecided", "opposite", "no", "undecided"]


def test_verdict():
    v = lambda below, high: md.verdict(dict(enumerate(zip(below, high))))  # noqa: E731
    y, n, no = ["yes"] * 4, ["no", "opposite", "no", "no"], [None] * 4
    assert v(y, y) == "supports the candidate"
    assert v(y, n) == "only below"
    assert v(["yes", "undecided", "no", "no"], y) == "only above"
    assert v(n, n) == "speaks against" and v(n, y).startswith("speaks against, though")
    assert v(y, ["yes", None, None, None]).startswith("undecided: below yes")
    assert v(["yes", None, None, None], y).startswith("undecided: above yes")
    assert v(["yes", "yes", None, None], [None, None, "yes", "yes"]).startswith("undecided: both")
    assert v(no, no) == "undecided" and v(["yes", "no"], ["no", "no"]) == "undecided"
    assert md.verdict({}, False).startswith("these runs cannot judge")


def test_group_words():
    res = {"noise": {"year": [0.2] * 4, "May-Oct": [0.3] * 4, "Nov-Apr": [0.3] * 4}, "bias": {"g": [1.5, 1.5, -1, -2.5]}, "trial": [0, 0, 0, 3]}
    d, zero = np.array([[-0.6, -0.1, 0.5, 1.0]]), {"May-Oct": np.zeros(4)}
    assert md.group_words(d, -0.5, zero, res, "g") == ["yes", "undecided", "yes", "not used"]
    assert md.group_words(d, 0.5, zero, res, "g")[0] == "undecided"  # 2 m goes the other way
    assert md.group_words(d, -0.5, {"May-Oct": np.array([0.4, 0, 0, 0])}, res, "g")[0] == "undecided"
    eight = np.repeat(d, 8, 0)
    assert md.group_words(eight, -0.5, zero, res, "g")[0] == "yes"
    eight[:2, 0] = 0.1
    assert md.group_words(eight, -0.5, zero, res, "g")[0] == "undecided"


def test_band_and_bilinear():
    lat, lon = np.array([-30.0, -45, -55, -70]), np.arange(4) * 90.0
    r = types.SimpleNamespace(lat=lat, w=np.array([4.0, 3, 1, 9])[:, None] * np.ones(4))
    mask = np.ones((12, 4, 4), bool)
    mask[:, 1, 0] = False
    x = np.broadcast_to(lat[:, None], (12, 2, 4, 4)).copy()
    x[:, :, 1, 0] = np.nan
    assert np.allclose(md.band(x, mask, r), (9 * -45 + 4 * -55) / 13)
    assert np.allclose(md.band(x, mask, r, rows=[2]), -55)
    la, lo = np.arange(90, -91, -30.0), np.arange(0, 360, 30.0)
    a = la[:, None] + 10 * np.cos(np.radians(lo))
    y = md.bilinear(a, la, lo, np.array([-45.0, 10]), np.array([0.0, 345]))
    assert np.allclose(y[:, 0], [-35, 20]) and np.allclose(y[:, 1], [-45 + 5 * (1 + np.cos(np.pi / 6)), 10 + 5 * (1 + np.cos(np.pi / 6))])


def test_noise():
    assert np.allclose(md.noise(np.array([[1.0], [-1], [1], [-1]])), 2.228)
