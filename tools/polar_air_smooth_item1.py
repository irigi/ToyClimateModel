#!/usr/bin/env python3
"""Item 1, fast, T42, smoothing 12 h, read by section 12 of docs/plans/investigation-polar-air.md (question 328).

  tools/polar_air_smooth_item1.py CHANGED CONTROL [--csv F.csv]     days 4100-4600 against 4000-4500

Ring poleward of 80 degrees, both hemispheres; se = standard error of the block means, both runs in quadrature; significant:
beyond 2.8 se. The rows and their words are those of section 7. No verdict on item 1.
"""
import argparse
import csv
import json

import numpy as np

import polar_air_budget as pab
import polar_air_change as pac

NEW, OLD, N = (4100, 4600), (4000, 4500), 5
SHARE, WRONG, NOT = "a share", "the wrong way", "not shown"


def one_word(rows):
    """The word of section 12 from {place: (change, se)}. Contradicting rows are both named, no word is chosen."""
    share = [k for k, (d, s) in rows.items() if d >= 2 and d > 2.8 * s]
    wrong = [k for k, (d, s) in rows.items() if d < 0 and -d > 2.8 * s]
    if share and wrong:
        return f"no common word: {SHARE} in the {share[0]}, {WRONG} in the {wrong[0]}"
    return SHARE if share else WRONG if wrong else NOT


def planet(new, old):
    """Global means of the saved maps against the limits of section 7."""
    g = lambda r, n: float((np.mean([np.load(d / f"climatology/mean_{n}.npy").astype(float) for d in r.dirs], axis=0).mean(-1) * r.all.w).sum() / 2)
    dt, ev = g(new, "ts") - g(old, "ts"), 100 * (g(new, "evap") / g(old, "evap") - 1)
    print(f"whole planet: T_s {dt:+.2f} K (limit 1), evaporation {ev:+.1f} % (limit 10): "
          + ("CHANGED, to be written beside the word" if abs(dt) > 1 or abs(ev) > 10 else "within the limits"))


def recorded(run):
    x = np.array([json.loads((d / "run_health.json").read_text())["closure"]["energy_atm_W_m2"] for d in run.dirs])
    return x.mean(), x.std(ddof=1) / np.sqrt(len(x))


def main(new, old, out=None):
    pac.one_change(new, old, "tau12", truncation=42, locked=True)
    new, old = pac.load(new, NEW), pac.load(old, OLD)
    for r in (new, old):
        if len(r.parts) != N:
            raise SystemExit(f"{r.label}: {len(r.parts)} blocks in the window, the plan has {N}")
    pair, table = [(1, new), (-1, old)], []

    def row(name, f, words=None):
        (a, sa), (b, sb), (d, se) = new.stat(f), old.stat(f), pac.combine(f, pair)
        w = words(d, se) if words else ""
        print(f"{name:<34} 2.4 h {b:9.2f} ({sb:.2f})  12 h {a:9.2f} ({sa:.2f})  change {d:+7.2f} ({se:.2f}), significant from {2.8 * se:.2f}  {w}")
        table.append([name, b, sb, a, sa, d, se, w])
        return d, se

    print("\nfrozen rows, K")
    lim = lambda d, se: pac.words(d, se, 2.0, SHARE)
    rows = {"air": row("air, sigma 0.65-0.9", pac.COLD, lim), "ground": row("ground, T_s", pac.GROUND, lim)}
    print(f"in the plan's words: {one_word(rows)}   (\"not shown\" does not mean \"no share\")")
    print("\nbeside them, no limit")
    band = lambda a, b: lambda m: float(m.ring(m.ts3.mean(-1), a, b))
    row("planet, T_s", band(0, 90))
    row("equator 0-10, T_s", band(0, 10))
    for n in ("0.65-0.9", "below 0.9", "column"):
        zone = next(x for x in pab.LAYERS if x[0] == n)
        for k in ("winds", "mmc", "eddy", "bl", "lw"):
            row(f"{k}, {n}, W m-2", lambda m: float(m.layer(k, pab.RINGS[0], zone)))
    planet(new, old)
    print("night side T_s, mean and minimum: " + " against ".join("{:.2f}, {:.2f} K".format(*pac.night(r)) for r in (new, old)) + " - not judged")
    print("energy made in the air, recorded, + made, - lost: " + " against ".join("{:+.4f} ({:.4f})".format(*recorded(r)) for r in (new, old)) + " W m-2")
    if out:
        with open(out, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["quantity", "control", "se_control", "changed", "se_changed", "change", "se_change", "word"])
            w.writerows([[x if isinstance(x, str) else f"{x:.4g}" for x in r] for r in table])


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("changed")
    ap.add_argument("control")
    ap.add_argument("--csv")
    a = ap.parse_args()
    main(a.changed, a.control, a.csv)
