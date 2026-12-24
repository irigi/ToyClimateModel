#!/usr/bin/env python3
"""Self-test of tools/southern_ocean_air.py on cases with known answers.   $P tools/test_southern_ocean_air.py"""
import itertools
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import southern_ocean_air as so  # noqa: E402  first: it limits the threads
import numpy as np  # noqa: E402

ls = so.ls


def test_bilinear():
    la, lo = np.linspace(-90, 90, 121), np.arange(240) * 1.5
    a = np.cos(np.radians(lo))[None, :] + 0.01 * la[:, None]
    want = np.cos(np.radians(ls.LON))[None, :] + 0.01 * ls.LAT[:, None]
    assert abs(so.bilinear(a, la, lo, ls.LAT, ls.LON) - want).max() < 2e-4
    assert abs(so.bilinear(a[::-1], la[::-1], lo, ls.LAT, ls.LON) - want).max() < 2e-4
    half = np.where(la[:, None] < 0, 1.0, np.nan) * np.ones((1, 240))
    x = so.bilinear(half, la, lo, ls.LAT, ls.LON)
    assert np.nanmin(x) == np.nanmax(x) == 1 and np.isnan(x[ls.LAT > 1]).all() and np.isfinite(x[ls.LAT < -2]).all()


def test_shapley():
    f = lambda c: 3 * c[0] - 2 * c[1] + 0.5 * c[2] + 4 * c[0] * c[3]  # noqa: E731
    v = {c: f(c) for c in itertools.product((0, 1), repeat=4)}
    assert np.allclose(so.shapley(v, 4), [5, -2, 0.5, 2])


def test_words():
    assert so.gap_word(-18, 9, 7) == "the gap is real" and so.gap_word(-18, 9, -8) == "the gap is mostly the reference's"
    assert so.gap_word(-18, 9, -3) == "real in sign, size uncertain" and so.gap_word(0, 9, -3).startswith("undecided")
    assert so.part_word([0.6, 0.5], [0.1, -0.2]) == "main cause" and so.part_word([0.6, 0.5], [0.1, -0.7]) != "main cause"
    assert so.part_word([0.6, 0.3], [0, 0]) == "contributes" and so.part_word([0.1, -0.3], [0, 0]) == "not" and so.part_word([0.1, 0.3], [0, 0]) == "undecided"


def test_heights():
    assert so.height_word([1.0, 0.9, 0.5, 0.3, 0.1], 0.3) == "made in the lowest layer"
    assert so.height_word([1.0, 1.2, 1.6, 0.3, 0.1], 0.3) == "both stay open"  # largest aloft (found by the review)
    assert so.height_word([1.0, 1.0, 0.9, 0.8, 0.1], 0.8) == "the whole lower air mass" and so.height_word([1.0, 1, 1, 0.5, 0], 0.5) == "both stay open"


def test_given_height():
    """The same air given at 2 m and at 10 m has the same flux, near neutral and stable; at 2 m the function is ladder_sheet's."""
    ts, u, ps = np.full(3, 283.0), np.array([9.0, 6.0, 12.0]), np.full(3, 99300.0)
    qs = so.shs.SALT * so.shs.qsat(ts, ps)
    t2, q2 = ts - [2.0, -1.0, 0.2], 0.8 * qs
    for lw in ("momentum", "smooth"):
        a, b = so.lowest(ts, qs, t2, q2, u, ps, lw), ls.lowest(ts, qs, t2, q2, u, ps, lw)
        assert np.allclose(a[4][0], b[4][0]) and np.allclose(a[4][1], b[4][1])
        t10, q10, h, e = so.at10(ts, qs, t2, q2, u, ps, lw)
        c = so.lowest(ts, qs, t10, q10, u, ps, lw, 10.0)[4]
        assert abs(c[0] - h).max() < 0.02 and abs(c[1] - e).max() < 0.05, (c[0] - h, c[1] - e)


def test_ship_pressure():
    o, raw = so.nocs(), so.shs.nocs()
    d, ps = np.nanmean(1e3 * o["dq10"] - raw["dq"], axis=(0, 2)), np.nanmean(so.era5()["ps"], axis=(0, 2))
    j = np.where((ls.LAT < -56) & so.BAND)[0]  # no land here; saturation humidity goes nearly as 1/p
    assert np.allclose(d[j], np.nanmean(raw["qs"], axis=(0, 2))[j] * (101300 / ps[j] - 1), rtol=0.1) and (d[j] > 0.05).all()


def test_stamp():
    p = so.OUT / "test_1of1.npz"
    so.collect(p, ["a"], [((np.array([0]), np.array([1]), np.array([2])), [np.array([1.0])], np.array([1.0]))], "old")
    so.merged("test", ["a"], "old")
    try:
        so.merged("test", ["a"], "new")
    except SystemExit:
        return p.unlink()
    raise AssertionError("not refused")


def test_air():
    q = so.bolton(np.array([283.15]), 1e5)  # vapour pressure at 10 degC: 12.27 hPa
    assert abs(q[0] - 0.622 * 12.27 / (1000 - 0.378 * 12.27)) < 2e-5
    ts = np.array([283.0, 283.0])
    qs = so.shs.SALT * so.shs.qsat(ts, 1e5)
    assert so.stable(ts, qs, np.array([285.0, 280.0]), 0.8 * qs).tolist() == [1, 0]
    assert np.array(so.bins(np.array([-3, -1, 1, 3, 5.0]))).tolist() == np.eye(5).tolist()
    assert abs(so.column(92000.0, [100000, 85000], [280, 270]) - (270 + 10 * np.log(92 / 85) / np.log(100 / 85))) < 1e-9
    assert all(so.cell(ls.LAT) == np.arange(64))


def test_laws_and_signs():
    """Cold air over a warm sea gives heat to the air; the rebuilt state returns the saved 2 m values; collect keeps weights."""
    ts, t2, u, ps = np.array([283.0, 283.0]), np.array([281.0, 284.0]), np.array([9.0, 9.0]), np.full(2, 1e5)
    qs = so.shs.SALT * so.shs.qsat(ts, ps)
    for h, e in (so.law(ts, t2, 0.8 * qs, u, ps), *(ls.lowest(ts, qs, t2, 0.8 * qs, u, ps, w)[4][:2] for w in ("momentum", "smooth"))):
        assert h[0] > 10 and h[1] < -5 and (e > 20).all()
    p = so.OUT / "test_1of1.npz"
    so.collect(p, ["a"], [((np.array([0, 0]), np.array([1, 1]), np.array([2, 2])), [np.array([1.0, 4.0])], np.array([1.0, 2.0]))])
    assert abs(so.merged("test", ["a"])["a"][0, 1, 2] - 3) < 1e-12
    p.unlink()


def test_after():
    mass, heat = np.array([1000.0, 500.0]), np.array([-1e-5, 1e-5])  # top layer first; the sea gives 2 W m-2
    assert np.allclose(so.flux_up(2.0, heat, mass), [2 + so.CP * (0.01 - 0.005), 2 - so.CP * 0.005])
    z = so.heights(np.full(3, 280.0), np.zeros(3), np.array([95000.0, 90000, 80000]), 1e5)
    assert np.allclose(z, so.RD * 280 / so.G * np.log(1e5 / np.array([95000.0, 90000, 80000])))


def test_profile():
    ps, sst = np.full((12, 64, 128), 1e5), np.full((12, 64, 128), 280.0)
    level = np.array([70000.0, 85000, 92500, 100000])
    t = np.broadcast_to(280 + 10 * np.log(level / 1e5)[None, :, None, None], (12, 4, 64, 128))
    x = so.profile(np.concatenate([t[:, :1] - 5, t], 1), ps, sst, sst, level=np.append(50000.0, level))
    j = np.where(so.BAND)[0][0]
    assert np.allclose(x[:4, 0, j, 0], 10 * np.log([so.shs.SIGMA_L, 0.925, 0.85, 0.7])) and np.isnan(x[:, :, ~so.BAND]).all()


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f()
            print("ok", n)
