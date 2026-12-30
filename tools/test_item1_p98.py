"""python3 tools/test_item1_p98.py: words and settings check of the information run of question 425, on made-up input."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from item1_p98_check import Broken, compare  # noqa: E402
from item1_p98_read import word  # noqa: E402


def refused(new, old):
    try:
        compare(new, old)
    except Broken:
        return True
    return False


def test_words():
    assert word(8, 1, -3) == "the constant is the main cause"
    assert word(8, 1, -6) == "a share" and word(3, 1, 0) == "a share"
    assert word(8, 4, 0) == "not shown" and word(1.5, 0.1, 0) == "not shown" and word(-2, 1, 0) == "not shown"
    assert word(-4, 1, 0) == "the wrong way"


def test_settings():
    old = {"dt": 600.0, "length": 1, "physics": {"radiation": {"tau_q": 0.01001, "f": 1}, "clouds": None}}
    new = {"dt": 600.0, "length": 2, "physics": {"radiation": {"tau_q": 0.1001, "f": 1}, "clouds": None}}
    assert not refused(new, old)
    assert refused(old, old)  # nothing changed
    assert refused({**new, "dt": 300.0}, old)
    assert refused({**new, "extra": 1}, old)  # a key more
    assert refused({**new, "physics": {"radiation": {"tau_q": 0.1001, "f": 1}}}, old)  # a key less, even an empty one
    assert refused({**new, "physics": {"radiation": {"tau_q": 0.1, "f": 1}, "clouds": None}}, old)


if __name__ == "__main__":
    test_words()
    test_settings()
    print("ok")
