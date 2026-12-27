#!/usr/bin/env python3
"""The changed runs of docs/plans/investigation-polar-air.md, sections 5 (ii) and 7, read by the plan's limits.

  tools/polar_air_change.py item1 CHANGED CONTROL             Ri_c: days 4100-4600 against 4000-4500
  tools/polar_air_change.py item9 tau12|ric NEW3 OLD3 [NEW1 OLD1]   3 bar and 1 bar, days 3300-4500 of all

Ring poleward of 80 degrees, both hemispheres. se = standard error of the block means, runs added in quadrature; a layer
difference such as X is formed in each block first. Significant: beyond 2.8 se. No verdict on a benchmark.
"""
import json
import sys
from pathlib import Path

import numpy as np

import polar_air_budget as pab

RING = (80, 90)


def temp(lo, hi):
    """Mass-weighted temperature of the ring between two sigma values."""
    def f(m):
        s = (m.sig >= lo) & (m.sig < hi)
        return float((m.ring(m.t, *RING)[s] * m.dsig[s]).sum() / m.dsig[s].sum())
    return f


UP, COLD, LOW = temp(0.2, 0.4), temp(0.65, 0.9), temp(0.65, 1.01)
GROUND = lambda m: float(m.ring(m.ts3.mean(-1), *RING))  # noqa: E731
EXCESS = lambda m: UP(m) - LOW(m)  # noqa: E731


def combine(f, runs):
    """Sum of sign * value over (sign, run), and its se."""
    x = [(s, *r.stat(f)) for s, r in runs]
    return sum(s * v for s, v, _ in x), float(np.sqrt(sum(e * e for *_, e in x)))


def words(d, se, limit, yes="carries a share"):
    """The plan's words for a change d that counts from `limit` on (its sign is the sign that counts)."""
    if not abs(d) > 2.8 * se:
        return "not shown"
    if d * np.sign(limit) >= abs(limit):
        return yes
    return "the wrong way" if d * np.sign(limit) <= -abs(limit) else "acts, too small to count"


def line(name, d, se, verdict=""):
    print(f"{name:<52} {d:+7.2f} K, se {se:.2f}, 2.8 se {2.8 * se:.2f}   {verdict}")


def planet(new, old, test):
    """Global means of the saved maps: has the whole planet changed?"""
    def g(r, n):
        x = np.mean([np.load(d / f"climatology/mean_{n}.npy").astype(float) for d in r.dirs], axis=0).mean(-1)
        return float((x * r.all.w).sum() / 2)
    dt, ev = g(new, "ts") - g(old, "ts"), g(new, "evap") / g(old, "evap") - 1
    if test != "ric":
        print(f"whole planet: T_s {dt:+.2f} K, evaporation {100 * ev:+.1f} % (no limit in the plan for this test)")
        return
    print(f"whole planet: T_s {dt:+.2f} K (limit 1), evaporation {100 * ev:+.1f} % (limit 10): "
          + ("CHANGED, the pole's change cannot be put down to the mixing at the pole" if abs(dt) > 1 or abs(ev) > 0.1
             else "within the limits"))


def night(r):
    x = np.mean([np.load(d / "climatology/mean_ts.npy").astype(float) for d in r.dirs], axis=0)
    m = json.loads((r.dirs[0] / "meta.json").read_text())
    lon = 360 * np.arange(x.shape[1]) / x.shape[1] - m["config"]["orbit"]["substellar_lon"]
    dark = np.cos(np.radians(r.all.lat))[:, None] * np.cos(np.radians(lon)) <= 1e-9
    w = r.all.w[:, None] * dark
    return (x * w).sum() / w.sum(), x[dark].min()


def rows(r):
    """Equatorial rows minus outermost rows, as judged."""
    x, n = r.all.ts3.mean(-1), r.all.lat.size
    return x[n // 2 - 1:n // 2 + 1].mean() - x[[0, -1]].mean()


def healthy(path):
    """Refuse a run of which any block, also one before the window, broke a limit of the plan (sections 5 and 6)."""
    for d in pab.blocks(path):
        h = json.loads((d / "run_health.json").read_text())
        x = h["courant_max"]["value"], pab.Mean([d]).resid_max, abs(h["closure"]["energy_atm_W_m2"])
        if not (x[0] <= 0.8 and x[1] <= 0.01 and x[2] <= 0.3):
            raise SystemExit(f"{d} is not read: Courant {x[0]:.3f} (0.8), residual {x[1]:.1e} K/day (0.01), "
                             f"energy closure {x[2]:.3f} W/m2 (0.3)")


def flat(x, at=""):
    if isinstance(x, dict):
        return {k: v for n, y in x.items() for k, v in flat(y, f"{at}.{n}" if at else n).items()}
    return {at: x}


def config(path):
    """Settings of a run that act on the state, one entry per key."""
    c = flat(json.loads((pab.blocks(path)[0] / "meta.json").read_text())["config"])
    skip = ("description", "length", "climatology", "output_", "diagnostics_every", "initial_condition")
    return {k: v for k, v in c.items() if not k.startswith(skip)}


def one_change(new, old, test, **expect):
    """The two runs are the case they should be and differ in the one key of the test, in the right direction."""
    a, b = config(new), config(old)
    for c, path in ((a, new), (b, old)):
        m = json.loads((pab.blocks(path)[0] / "meta.json").read_text())
        have = {"bar": round(float(np.load(pab.blocks(path)[0] / "climatology/heat_ps.npy").mean()) / 1e5), "truncation": m["truncation"],
                "locked": m["config"]["orbit"]["tidally_locked"]}
        wrong = {k: (have[k], v) for k, v in expect.items() if have[k] != v}
        if wrong:
            raise SystemExit(f"{path}: not the run expected here (is, should be): {wrong}")
    d = {k: (b.get(k), a.get(k)) for k in sorted(set(a) | set(b)) if a.get(k) != b.get(k)}
    if test == "tau12":
        ok = d == {"diffusion.tau": (8640.0, 43200.0)}
    else:  # one key of the boundary layer, 0.25 in the changed run
        ok = len(d) == 1 and all("ri" in k.split(".")[-1] and v[1] == 0.25 and v[0] in (None, 1.0) for k, v in d.items())
    if not ok:
        raise SystemExit(f"{new} against {old}: not the one change of {test} (control, changed): {d}")
    print(f"changed key (control, changed): {d}")


def load(path, days):
    healthy(path)
    r = pab.Run(path, days)
    r.dirs = pab.blocks(path, days)
    pab.closure(r)
    return r


def item1(new, old):
    one_change(new, old, "ric", truncation=42, locked=True)
    new, old = load(new, (4100, 4600)), load(old, (4000, 4500))
    pair = [(1, new), (-1, old)]
    print(f"\n{new.label} minus {old.label}")
    for name, f in (("air, sigma 0.65-0.9", COLD), ("ground, T_s", GROUND)):
        d, se = combine(f, pair)
        line(name, d, se, words(d, se, 2.0))
    print('"not shown" does not mean "no share" (plan, section 7)')
    planet(new, old, "ric")
    print("night side T_s, mean and minimum: " + " against ".join("{:.2f}, {:.2f} K".format(*night(r)) for r in (new, old)) + " - not judged")


def item9(test, new3, old3, new1=None, old1=None):
    d = (3300, 4500)
    one_change(new3, old3, test, truncation=21, locked=False, bar=3)
    if new1:
        one_change(new1, old1, test, truncation=21, locked=False, bar=1)
    a, b = load(new3, d), load(old3, d)
    for name, x, y in [("3 bar", a, b)] + ([("1 bar", load(new1, d), load(old1, d))] if new1 else []):
        print(f"\n{name}: {x.label} minus {y.label}")
        for n, f in (("air, sigma 0.2-0.4", UP), ("air, sigma 0.65-0.9", COLD), ("air, sigma 0.65-1", LOW), ("ground, T_s", GROUND)):
            v, se = combine(f, [(1, x), (-1, y)])
            line(n, v, se, "" if abs(v) > 2.8 * se else "not shown")
        planet(x, y, test)
        if name == "1 bar":
            four, ctl = [(1, a), (-1, b), (-1, x), (1, y)], [(1, b), (-1, y)]
            x0 = combine(EXCESS, ctl)[0]
            print("\n3 minus 1 bar, changed minus control")
            v, se = combine(EXCESS, four)
            line(f"excess X (control {x0:.2f} K; limit a quarter)", v, se,
                 words(v, se, -x0 / 4, "part of the cause" if test == "tau12" else "carries a share"))
            v, se = combine(GROUND, four)
            line(f"rise of the ground (control {combine(GROUND, ctl)[0]:.2f} K; limit 1)", v, se,
                 words(v, se, 1.0) if test == "ric" else "(no limit in the plan)")
            if test == "ric":
                print('"not shown" does not mean "no share": at the ground only about 1.9 K can be significant (plan, section 7)')
            print("equator minus pole rows, 1 and 3 bar: " + " against ".join(f"{rows(p):.2f}, {rows(q):.2f} K" for p, q in ((x, a), (y, b)))
                  + " - not judged")
    if not new1:
        print("no share is read before the 1-bar run")


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) == 3 and a[0] == "item1":
        item1(*a[1:])
    elif len(a) in (4, 6) and a[0] == "item9" and a[1] in ("tau12", "ric"):
        item9(*a[1:])
    else:
        sys.exit(__doc__)
