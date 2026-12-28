#!/usr/bin/env python3
"""Self-test of tools/ladder_rain.py: python tools/test_ladder_rain.py"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import ladder_rain as lr  # noqa: E402


def test_old_limits_come_back():
    """With the old control (seven years, 349 mm/yr, humidity 0.328) the construction gives the numbers of "Question 142 (ii)"."""
    c = lr.construct(349.0, 116.2, 0.328, 7)
    assert (c["main cause at most"], c["not the main cause above"], round(c["chance error"])) == (233, 302, 25) and c["judgeable"]
    for rain, rh, v in ((181, 0.345, "Main cause"), (232.7, 0.379, "Moved, not removed"), (233.5, 0.33, "Contributes"), (302.0, 0.33, "Contributes"), (303, 0.33, "Not the main cause")):
        assert lr.verdict(c, rain, rh) == v == lr.pair.verdict(rain, rh - 0.328), (rain, rh)


def test_judgeable():
    """Two control years: the chance error is 31, so an excess below 62 mm/yr is not judged."""
    assert lr.construct(178, 116, 0.3, 2)["judgeable"] and not lr.construct(177.9, 116, 0.3, 2)["judgeable"]
    assert lr.verdict(lr.construct(170, 116, 0.3, 2), 100, 0.3) == "not judgeable on this control"


def test_mean_and_step():
    a, b = {"x": 1.0, "ok": True, "y": [8], "d": {"z": 2}}, {"x": 3.0, "ok": False, "y": [9], "d": {"z": 4}}
    assert lr.mean(a, b) == {"x": 2.0, "ok": False, "y": [8, 9], "d": {"z": 3.0}}
    assert lr.within_step("olr", -2.9) and not lr.within_step("olr", -3.1) and not lr.within_step("precip", 0)


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f()
            print("ok", n)
