"""Words of polar_air_smooth_item1.py on made-up numbers (python3 tools/test_polar_air_smooth_item1.py)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from polar_air_smooth_item1 import NOT, SHARE, WRONG, one_word  # noqa: E402


def test_words():
    w = lambda air, ground: one_word({"air": air, "ground": ground})
    assert w((5, 1), (0, 1)) == SHARE and w((0, 1), (5, 1)) == SHARE
    assert w((2.5, 1), (0, 1)) == NOT  # large enough, not significant
    assert w((1.5, 0.3), (0, 1)) == NOT  # significant, too small
    assert w((-3, 1), (0, 1)) == WRONG and w((-2.5, 1), (0, 1)) == NOT
    assert w((5, 1), (-5, 1)).startswith("no common word")


if __name__ == "__main__":
    test_words()
    print("ok")
