#!/usr/bin/env python3
"""The fixed widening factor of the 95 % errors of items 2 and 9 (question 433): made-up series, no model output.

    /home/blue-whale/Projects/ToyClimateModel/.venv/bin/python tools/planet_error_factor.py

Series: x_t = r x_{t-1} + e_t, e normal, stationary from the first value, true mean 0; ten values stand for ten yearly means.
Error as before: thai_hab1.summary (Student t, 9 degrees of freedom, widened by the likeness found in the ten values, never narrowed).
Factor: the smallest number, rounded up to 0.01, with which that error holds the true mean in 95 % of the series at r = 0.4.
"""
import math

import numpy as np

from thai_hab1 import summary, t975

SEED, N, YEARS, LIKENESS = 433, 400_000, 10, 0.4


def series(r, rng):
    x = np.empty((N, YEARS))
    x[:, 0] = rng.normal(size=N) / math.sqrt(1 - r * r)
    for i in range(1, YEARS):
        x[:, i] = r * x[:, i - 1] + rng.normal(size=N)
    return x


def mean_and_error(x):
    """thai_hab1.summary for many series at once (main() compares the two)."""
    m = x.mean(1)
    e = x - m[:, None]
    r = np.clip((e[:, 1:] * e[:, :-1]).sum(1) / (e * e).sum(1), 0.0, 0.9)
    return m, t975(YEARS - 1) * np.sqrt((e * e).sum(1) / (YEARS - 1) / YEARS) * np.sqrt((1 + r) / (1 - r))


def main():
    rng = np.random.default_rng(SEED)
    x = series(LIKENESS, rng)
    m, h = mean_and_error(x)
    for i in range(200):
        a, b, _, _ = summary(x[i])
        assert abs(a - m[i]) < 1e-9 and abs(b - h[i]) < 1e-9, (i, b, h[i])
    exact = float(np.quantile(np.abs(m) / h, 0.95))
    factor = math.ceil(exact * 100) / 100
    print(f"factor {factor:.2f} (exact {exact:.4f}; {N} series of {YEARS} values, seed {SEED}, likeness {LIKENESS})")
    print("likeness | one mean: before, with the factor | difference of two runs: before, with the factor")
    for r in (0.0, 0.2, 0.4, 0.6):
        (a, ea), (b, eb) = (mean_and_error(series(r, rng)) for _ in range(2))
        d, ed = np.abs(a - b), np.hypot(ea, eb)
        print(f"{r:8.1f} | {np.mean(abs(a) < ea):.3f}  {np.mean(abs(a) < factor * ea):.3f} | {np.mean(d < ed):.3f}  {np.mean(d < factor * ed):.3f}")


if __name__ == "__main__":
    main()
