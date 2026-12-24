"""Checks of tools/polar_station_reading.py on made-up data: python3 tools/test_polar_station_reading.py"""
import numpy as np

import polar_station_reading as p


def main():
    # the sun at the pole: height = declination; Summit's darkest month is December
    assert abs(p.zenith(2011, 172, 12.0, -90.0, 0.0) - (90 + 23.44)) < 0.1
    assert abs(p.zenith(2011, 355, 12.0, -90.0, 0.0) - (90 - 23.44)) < 0.1
    assert abs(p.zenith(2012, 80, 12.13, 0.0, 0.0)) < 0.5  # noon at the equator, equinox
    s = p.dark_hours(2011, 72.6, -38.5)
    assert s[11] == 744 and s[5] == 0
    pole = p.dark_hours(2011, -89.98, -24.8)
    assert pole[5] == 720 and pole[0] == 0
    # two months of different length of dark; one year lacks the second month
    y = np.repeat(p.YEARS, 2 * 744)
    m = np.tile(np.repeat([0, 11], 744), 3)
    v = np.where(m == 0, 10.0, 20.0) + (y - 2012)
    v[(y == 2013) & (m == 11)] = np.nan
    w = np.zeros(12)
    w[[0, 11]] = 1.0, 3.0
    ok = np.ones(y.size, bool)
    mean, low, high, single, share, months = p.measured((y, m, ok, 1.0, {"wind": v}, (72.6, -38.5)), w)["wind"]
    assert np.allclose(single, [16.5, 17.5, 17.375]) and np.allclose((low, high), (16.5, 17.5)) and months.sum() == 2 and abs(share - 0.25) < 1e-12
    assert abs(mean - (10.0 * 1 + 19.5 * 3) / 4) < 1e-12
    assert p.wind_check(2.0, 4, 5) == "too low" and p.wind_check(3.0, 4, 5) == "within the limits" and p.wind_check(7, 4, 5) == "too high"
    assert p.verdict(24, 12, 20, 18, 22) == "away" and p.verdict(40, 25, 20, 18, 22) == "toward"
    assert p.verdict(24, 22, 20, 18, 22) == "not to be told apart" and p.verdict(19, 21, 20, 18, 22) == "not to be told apart"
    nan = float("nan")
    assert p.verdict(24, 12, nan, nan, nan) == p.wind_check(2, nan, nan) == "no measurement"
    empty = p.measured((y, m, ok, 1.0, {"wind": v * nan}, (72.6, -38.5)), w)["wind"]
    assert np.isnan(empty[0]) and np.isnan(empty[1]) and empty[4] == 0
    print("polar_station_reading: ok")


if __name__ == "__main__":
    main()
