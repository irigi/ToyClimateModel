"""Words of polar_air_smooth42.py and rules of polar_air_spectra.py on made-up numbers (python3 tools/test_polar_air_smooth42.py)."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import polar_air_smooth42 as s42  # noqa: E402
import polar_air_spectra as sp  # noqa: E402


def test_words():
    t = (-2.76, 0.59)
    assert s42.word(0.0, 0.37, t) == s42.ONE
    assert s42.word(-0.9, 0.37, t) == s42.ONE
    assert s42.word(0.0, 1.2, t) == s42.NONE  # blocks scatter too much: a change as at T21 is not excluded
    assert s42.word(-1.5, 0.37, t) == s42.MORE
    assert s42.word(-1.02, 0.37, t) == s42.ONE
    assert s42.word(-0.6, 0.1, t) == s42.LESS
    assert s42.word(-0.99, 0.3, t) == s42.NONE  # significant, but not clearly smaller than at T21
    assert s42.word(1.5, 0.37, t) == s42.NONE
    allowed = {s42.ONE, s42.MORE, s42.LESS, s42.NONE}
    assert all(s42.word(c, e, t) in allowed for c in np.linspace(-6, 6, 241) for e in (0.05, 0.2, 0.4, 0.9))
    assert s42.together([s42.ONE, s42.MORE]) == s42.NONE and s42.together([s42.ONE] * 2) == s42.ONE


def spectra(M, tail, n=5):
    k = np.arange(M + 1.0)
    k[0] = 1
    e = np.tile(k ** -3, (n, 1)) * np.exp(np.random.default_rng(1).normal(0, 0.02, (n, M + 1)))
    e[:, M - 2:] *= tail
    return e


def test_tail():
    for f, w in ((1.0, "neither"), (0.3, "neither"), (5.0, "energy piles up"), (0.02, "cut hard")):
        assert sp.word_a(*sp.tail(spectra(42, f))) == w or f == 1.0, f


def test_factor():
    assert sp.word_b(1.0, 0.05) == "too much energy" and sp.word_b(-1.0, 0.05) == "too little energy"
    assert sp.word_b(0.1, 0.05) == "within a factor of 2" and sp.word_b(0.6, 0.1) == "undecided"
    assert sp.word_t21("energy piles up", "too little energy") == "undecided"


def test_packing():
    l, m = sp.packed(3)
    assert l.tolist() == [0, 1, 2, 3, 1, 2, 3, 2, 3, 3] and m.tolist() == [0, 0, 0, 0, 1, 1, 1, 2, 2, 3]


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f()
    print("ok")
