#!/usr/bin/env python3
"""The T42 smoothing pair of docs/plans/investigation-polar-air.md, section 10, read by the plan's limits.

  tools/polar_air_smooth42.py NEW3 OLD3 NEW1 OLD1     3 bar and 1 bar; new: 12 h, days 3300-4500, old: 2.4 h, days 1500-3000

D = T_s of the equatorial rows minus the outermost rows, and on equal areas (0-10 minus 80-90 degrees); delta = D(3 bar) -
D(1 bar); C = delta(new) - delta(old). se = standard error of the block means, runs added in quadrature. No verdict on item 9.
"""
import sys

import numpy as np

import polar_air_change as pac

T21 = {"rows": (-2.76, 0.59), "area": (-2.59, 0.55)}  # C at T21, 2.4 -> 12 h (docs/progress.md, investigation-polar-air, 4)
ONE, MORE, LESS, NONE = ("one effect", "more is hidden in the smoothing", "the finer grid needs less smoothing help", "undecided")


def d_rows(m, h=0):
    x, n = m.ts3.mean(-1), m.lat.size
    north, south = x[n // 2 - 1] - x[0], x[n // 2] - x[-1]
    return float({0: (north + south) / 2, 1: north, -1: south}[h])


def d_area(m, h=0):
    x = m.ts3.mean(-1)
    return float(m.ring(x, 0, 10, h) - m.ring(x, 80, 90, h))


def word(c, se, t21):
    """Exactly one of the plan's words for a change c; t21 = (change at T21, its se)."""
    if abs(c) <= 2.8 * se:
        return ONE if c - 2.8 * se > t21[0] else NONE
    if c <= -1:
        return MORE
    if c < 0 and c - t21[0] > 2.8 * np.hypot(se, t21[1]):
        return LESS
    return NONE


def together(words):
    return words[0] if len(set(words)) == 1 else NONE


def main(new3, old3, new1, old1):
    for n, o, bar in ((new3, old3, 3), (new1, old1, 1)):
        pac.one_change(n, o, "tau12", truncation=42, locked=False, bar=bar)
    n3, n1 = (pac.load(p, (3300, 4500)) for p in (new3, new1))
    o3, o1 = (pac.load(p, (1500, 3000)) for p in (old3, old1))
    for r, k in ((n3, 4), (n1, 4), (o3, 5), (o1, 5)):
        if len(r.parts) != k:
            raise SystemExit(f"{r.label}: {len(r.parts)} blocks in the window, the plan has {k}")
    four = [(1, n3), (-1, n1), (-1, o3), (1, o1)]
    print("\nequator minus pole, 3 minus 1 bar, K (not judged)")
    words = []
    for name, f in (("rows", d_rows), ("area", d_area)):
        (a, sa), (b, sb), (c, se) = (pac.combine(f, x) for x in ([(1, n3), (-1, n1)], [(1, o3), (-1, o1)], four))
        ns = [sum(s * f(r.all, h) for s, r in four) for h in (1, -1)]
        words.append(word(c, se, T21[name]))
        print(f"{name}: 12 h {a:+.2f} (se {sa:.2f}), 2.4 h {b:+.2f} ({sb:.2f}); change {c:+.2f} (se {se:.2f}, significant from {2.8 * se:.2f}; "
              f"north {ns[0]:+.2f}, south {ns[1]:+.2f}): {words[-1]}")
        print(f"      a change between {c - 2.8 * se:+.2f} and {c + 2.8 * se:+.2f} K is not excluded; "
              f"minus the change at T21 {c - T21[name][0]:+.2f} (se {np.hypot(se, T21[name][1]):.2f})")
    print("in the plan's words: " + together(words))
    x0 = pac.combine(pac.EXCESS, [(1, o3), (-1, o1)])[0]
    v, se = pac.combine(pac.EXCESS, four)
    pac.line(f"excess X (2.4 h: {x0:.2f} K; limit a quarter)", v, se, pac.words(v, se, -x0 / 4, "part of the cause at T42"))
    for name, f in (("air, sigma 0.2-0.4", pac.UP), ("air, sigma 0.65-1", pac.LOW), ("ground, T_s", pac.GROUND)):
        v, se = pac.combine(f, four)
        pac.line(name + ", 3 minus 1 bar", v, se, "" if abs(v) > 2.8 * se else "not shown")
    for bar, n, o in ((3, n3, o3), (1, n1, o1)):
        print(f"{bar} bar, ", end="")
        pac.planet(n, o, "tau12")
        print("  equator minus pole rows: " + ", ".join(f"{t} {r.stat(d_rows)[0]:.2f} ({r.stat(d_rows)[1]:.2f})" for t, r in (("12 h", n), ("2.4 h", o)))
              + " K - not judged")
    print('"one effect" does not say that nothing more is hidden, only that no more than the range above is')


if __name__ == "__main__":
    if len(sys.argv) != 5:
        sys.exit(__doc__)
    main(*sys.argv[1:])
