#!/usr/bin/env python3
"""Item 9 with the paper's sunlight: docs/plans/investigation-polar-air.md, section 14 (question 330), read by the plan's limits.

  tools/polar_air_sunlight.py R1|R2 NEW3 OLD3 NEW1 OLD1      3 bar and 1 bar, new runs and controls, all days 3000-4500

D = T_s of the equatorial rows minus the outermost rows, and on equal areas (0-10 minus 80-90 degrees); delta = D(3 bar) -
D(1 bar); C = delta(new) - delta(control). Kept days: 3300-4500, or 3600-4500 by the settling rule, the same for all four runs.
se = standard error of the block means, runs added in quadrature; significant: beyond 2.8 se. No verdict on item 9.
"""
import json
import sys

import numpy as np

import polar_air_change as pac
from polar_air_smooth42 import d_area, d_rows

SUN = {"physics.radiation.sw_path": (None, "vertical")}
KEYS = {"R1": SUN, "R2": {**SUN, "moisture.phases": (None, "vapour_liquid")}}
GRID = {"R1": (21, 8640.0), "R2": (42, 43200.0)}  # truncation and smoothing time [s] of both runs of a pair
TOWARDS, AWAY, SMALL, NOT, NONE = ("towards the paper", "away from the paper", "acts, too small to count", "not shown", "undecided")
PAPER = (-7.0, -3.0)
ALL, LAST = (3000, 4500), 3


def word(c, se):
    """The plan's word for a change c of delta (negative: towards the paper)."""
    if not abs(c) > 2.8 * se:
        return NOT
    return TOWARDS if c <= -1 else AWAY if c >= 1 else SMALL


def together(words):
    return words[0] if len(set(words)) == 1 else NONE


def place(d, se):
    """delta of the paper's set-up against the paper's reading range."""
    lo, hi = d - 2.8 * se, d + 2.8 * se
    if PAPER[0] <= lo and hi <= PAPER[1]:
        return "inside the paper's range"
    return "outside the paper's range" if hi < PAPER[0] or lo > PAPER[1] else "at the edge of the paper's range"


def second_out(x):
    """Settling rule: x = delta of the five blocks; is the second more than two errors of the last three from their mean?"""
    last = np.asarray(x[-LAST:], float)
    return bool(abs(x[1] - last.mean()) > 2 * last.std(ddof=1) / LAST ** 0.5)


def trend(y, days=300.0):
    """Straight line through the block means [K per 365.25 days] and its se."""
    t = np.arange(len(y)) * days / 365.25
    t = t - t.mean()
    b = float((t * y).sum() / (t * t).sum())
    r = np.asarray(y) - np.mean(y) - b * t
    return b, float(np.sqrt((r * r).sum() / (len(y) - 2) / (t * t).sum()))


def check(pair, new, old, bar):
    """The runs are the ones expected and differ in the named keys only."""
    m, tau = GRID[pair]
    for p in (new, old):
        c = pac.config(p)
        meta = json.loads((pac.pab.blocks(p)[0] / "meta.json").read_text())
        have = (meta["truncation"], c["diffusion.tau"], round(float(np.load(pac.pab.blocks(p)[0] / "climatology/heat_ps.npy").mean()) / 1e5))
        if have != (m, tau, bar):
            raise SystemExit(f"{p}: not the run expected here (truncation, smoothing time, bar): {have}")
    a, b = pac.config(new), pac.config(old)
    d = {k: (b.get(k), a.get(k)) for k in sorted(set(a) | set(b)) if a.get(k) != b.get(k)}
    if d != KEYS[pair]:
        raise SystemExit(f"{new} against {old}: not the changes of {pair} (control, changed): {d}")
    print(f"{bar} bar, changed keys (control, changed): {d}")


def polar(lo, hi, h):
    """Temperature of the ring's air between two sigma values, or of its ground (lo None), one hemisphere (+1 north, -1 south) or both (0)."""
    if lo is None:
        return lambda m: float(m.ring(m.ts3.mean(-1), *pac.RING, h))

    def f(m):
        s = (m.sig >= lo) & (m.sig < hi)
        return float((m.ring(m.t, *pac.RING, h)[s] * m.dsig[s]).sum() / m.dsig[s].sum())
    return f


def globe(r, name):
    """Global mean of a saved map, one value per block."""
    return np.array([float((np.load(d / f"climatology/mean_{name}.npy").astype(float).mean(-1) * r.all.w).sum() / 2) for d in r.dirs])


def main(pair, new3, old3, new1, old1):
    check(pair, new3, old3, 3)
    check(pair, new1, old1, 1)
    runs = [pac.load(p, ALL) for p in (new3, new1, old3, old1)]
    if any(len(r.parts) != 5 for r in runs):
        raise SystemExit("the plan has five blocks in every run")
    n3, n1, o3, o1 = runs
    print("\nall five blocks (days 3000-4500 by 300), K")
    for name, f in (("delta, rows", d_rows), ("delta, area", d_area), ("excess X", pac.EXCESS)):
        for t, a, b in (("new", n3, n1), ("control", o3, o1)):
            print(f"  {name:<12} {t:<8}" + "".join(f"{f(p) - f(q):8.2f}" for p, q in zip(a.parts, b.parts)))
    for t, r in (("new 3 bar", n3), ("new 1 bar", n1), ("ctl 3 bar", o3), ("ctl 1 bar", o1)):
        print(f"  global T_s   {t:<9}" + "".join(f"{x:8.2f}" for x in globe(r, "ts")))
    out = second_out([d_rows(p) - d_rows(q) for p, q in zip(n3.parts, n1.parts)])
    days = (3600 if out else 3300, 4500)
    print(f"settling rule: the second block is {'LEFT OUT' if out else 'kept'}; kept days {days[0]}-{days[1]} in all four runs")
    n3, n1, o3, o1 = (pac.load(p, days) for p in (new3, new1, old3, old1))
    settled = True
    for t, r in (("3 bar", n3), ("1 bar", n1), ("control 3 bar", o3), ("control 1 bar", o1)):
        b, se = trend(globe(r, "ts"))
        new = not t.startswith("control")
        settled &= not (new and abs(b) > 0.02)
        print(f"  trend of global T_s, {t}: {b:+.3f} K/yr (se {se:.3f})" + (" (limit 0.02 for R2)" if new else ""))
    read = pair == "R1" or settled
    if not read:
        print("NOT SETTLED: the numbers below are printed without a reading")
    say = lambda w: w if read else "no reading"  # noqa: E731

    four, ctl = [(1, n3), (-1, n1), (-1, o3), (1, o1)], [(1, o3), (-1, o1)]
    print("\nequator minus pole, 3 minus 1 bar, K (not judged)")
    ws, ps = [], []
    for name, f in (("rows", d_rows), ("area", d_area)):
        (a, sa), (b, sb), (c, se) = (pac.combine(f, x) for x in ([(1, n3), (-1, n1)], ctl, four))
        ns = [sum(s * f(r.all, h) for s, r in four) for h in (1, -1)]
        ws.append(word(c, se))
        ps.append(place(a, sa))
        print(f"{name}: new {a:+.2f} (se {sa:.2f}), control {b:+.2f} ({sb:.2f}); change {c:+.2f} (se {se:.2f}, significant from {2.8 * se:.2f}; "
              f"north {ns[0]:+.2f}, south {ns[1]:+.2f}): {say(ws[-1])}")
        print(f"      a change between {c - 2.8 * se:+.2f} and {c + 2.8 * se:+.2f} K is not excluded")
        if pair == "R2":
            print(f"      against the paper's -5 (+-2): {a + 5:+.2f} K; {say(ps[-1])}")
    print("in the plan's words: " + say(together(ws)) + (f"; {say(together(ps))}" if pair == "R2" else ""))
    x0 = pac.combine(pac.EXCESS, ctl)[0]
    v, se = pac.combine(pac.EXCESS, four)
    pac.line(f"excess X (control {x0:.2f} K; limit a quarter)", v, se, say(pac.words(v, se, -x0 / 4, "a share")))
    for name, f in (("air, sigma 0.2-0.4", pac.UP), ("air, sigma 0.65-1", pac.LOW), ("ground, T_s", pac.GROUND)):
        v, se = pac.combine(f, four)
        pac.line(name + ", 3 minus 1 bar", v, se, "" if abs(v) > 2.8 * se else "not shown")
    print("\nwhole planet, new minus control (no limit: the sunlight itself is changed)")
    for bar, n, o in ((3, n3, o3), (1, n1, o1)):
        g = {k: (globe(n, k).mean(), globe(o, k).mean()) for k in ("ts", "asr", "rsds", "evap")}
        print(f"  {bar} bar: T_s {g['ts'][0]:.2f} ({g['ts'][0] - g['ts'][1]:+.2f}) K, absorbed sunlight {g['asr'][0]:.1f} ({g['asr'][0] - g['asr'][1]:+.1f}) "
              f"and sunlight at the ground {g['rsds'][0]:.1f} ({g['rsds'][0] - g['rsds'][1]:+.1f}) W/m2, evaporation {100 * (g['evap'][0] / g['evap'][1] - 1):+.1f} %")
        print("         equator minus pole rows: " + ", ".join(f"{t} {r.stat(d_rows)[0]:.2f} ({r.stat(d_rows)[1]:.2f})" for t, r in (("new", n), ("control", o)))
              + " K - not judged")
        for name, lo, hi in (("ground, T_s", None, None), ("air, sigma 0.65-1", 0.65, 1.01), ("air, sigma 0.2-0.4", 0.2, 0.4)):
            (v, se), (n_, _), (s_, _) = (pac.combine(polar(lo, hi, h), [(1, n), (-1, o)]) for h in (0, 1, -1))
            pac.line(f"  ring, {name}, {bar} bar", v, se, ("" if abs(v) > 2.8 * se else "not shown") + f"   north {n_:+.2f}, south {s_:+.2f}")
    print('"not shown" does not mean "no effect"' + ("; two keys at once: which of them did it is not said" if pair == "R2" else ""))


if __name__ == "__main__":
    if len(sys.argv) != 6 or sys.argv[1] not in KEYS:
        sys.exit(__doc__)
    main(*sys.argv[1:])
