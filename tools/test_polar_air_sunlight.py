"""Rules of polar_air_sunlight.py on made-up numbers (python3 tools/test_polar_air_sunlight.py)."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import polar_air_sunlight as s  # noqa: E402


def test_words():
    assert s.word(0.0, 0.3) == s.NOT and s.word(-0.8, 0.3) == s.NOT and s.word(5.0, np.nan) == s.NOT
    assert s.word(-1.0, 0.3) == s.TOWARDS and s.word(1.2, 0.3) == s.AWAY
    assert s.word(-0.9, 0.3) == s.SMALL and s.word(0.9, 0.3) == s.SMALL
    assert s.together([s.NOT, s.SMALL]) == s.NONE and s.together([s.NOT] * 2) == s.NOT


def test_place():
    assert s.place(-5, 0.3) == "inside the paper's range"
    assert s.place(-3.5, 0.3) == s.place(-7.1, 0.3) == s.place(-5, 1.0) == "at the edge of the paper's range"
    assert s.place(-1, 0.3) == s.place(-9, 0.3) == "outside the paper's range"


def test_settling():
    assert not s.second_out([99, -3.0, -3.1, -2.9, -3.0])  # the first block plays no part
    assert s.second_out([-3.0, -2.0, -3.1, -2.9, -3.0]) and s.second_out([-3.0, -4.0, -3.1, -2.9, -3.0])


def test_trend():
    b, se = s.trend(280 + 0.05 * np.arange(4) * 300 / 365.25)
    assert abs(b - 0.05) < 1e-9 and se < 1e-9
    y = np.array([1.0, 2.0, 1.5, 2.5])
    c = np.polyfit(np.arange(4) * 300 / 365.25, y, 1, cov=True)
    assert np.allclose(s.trend(y), (c[0][0], c[1][0, 0] ** 0.5))


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f()
    print("ok")
