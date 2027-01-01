#!/usr/bin/env python3
"""The settling check for all planets (SPEC.md 9.5.2 as decided on 28 Dec 2026, question 366), beside 9.5.2 as first written. Gives no status.

Definition: docs/plans/planet-item-rules.md, "The settling check, once for all planets".
Usage: python tools/own_settling.py RUN[:PREVIOUS] ...
PREVIOUS is the run that ended where the window of RUN begins; needed only where sea ice exists (its restart holds the
ice thickness at that moment).
"""
import json
import pathlib
import sys

import numpy as np
import planet_gate

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from thai_hab1 import LF, RHO_ICE, summary, t975, widen  # noqa: E402

DAY, YEAR = 86400.0, 365.25


def state(run, name, w):
    """Area mean of a surface field in the run's restart (two values packed per complex number)."""
    x = np.load(run / "restart" / f"grid_{name}.npy").ravel()
    x = x.view(float) if np.iscomplexobj(x) else x
    return float((x.reshape(len(w), -1).mean(axis=1) * w).sum() / w.sum())


def check(run, prev=None):
    """(settled by the decided rule: True, False or None = too short, the lines to print)."""
    run, lines, short = pathlib.Path(run), [], False
    meta = json.loads((run / "meta.json").read_text())
    cfg = meta["config"]
    s = cfg["surface"]
    w = np.array(meta["grid"]["weights"], float)
    d = np.genfromtxt(run / "diagnostics.csv", delimiter=",", names=True)
    t = d["time_s"] / DAY
    orbit = cfg["orbit"]["year"] / DAY
    block = max(1, round(365.0 / orbit)) * orbit  # whole orbits nearest to 365 days (question 369)
    spinup = ((cfg.get("climatology") or {}).get("start") or 0.0) / DAY
    # pieces of a continued run start one row after the end of the previous one: allow for that row
    t0 = t[-1] - 10 * block if t[-1] - 10 * block >= t[0] - 1.01 else spinup
    have = t[-1] - max(t0, t[0] - 1.0)  # what the saved rows cover
    if have < 10 * block - 1.01:
        # decided 28 Dec 2026: a run too short for ten years is not judged; there is no weaker check
        short = True
        lines.append(f"{run.name}: {have / block:.1f} years of saved rows after the spin-up, ten are needed: NOT JUDGED (numbers only)")
    elif t0 < spinup - 1.01:
        short = True
        lines.append(f"{run.name}: the last ten years reach into the spin-up: NOT JUDGED (numbers only)")
    i0 = int(np.argmin(abs(t - t0)))
    n = len(t) - i0
    if n < 4:
        return None, lines + [f"{run.name}: {n} rows in the window: no check"]
    nb = int((t[-1] - t0) / block + 0.02)
    k = np.floor((t[i0:] - t0 - 1e-6) / block).astype(int)
    counts = np.bincount(np.clip(k, 0, max(nb - 1, 0)), minlength=max(nb, 1))
    if nb >= 4 and counts.min() >= 12:
        _, _, slope, err = summary(np.bincount(np.clip(k, 0, nb - 1), weights=d["ts"][i0:]) / counts)
        slope, err, how = slope * YEAR / block, err * YEAR / block, f"{nb} blocks of {block:.0f} d"
    else:
        x = (t[i0:] - t[i0]) / YEAR
        xc = x - x.mean()
        slope = float(xc @ d["ts"][i0:] / (xc @ xc))
        res = d["ts"][i0:] - d["ts"][i0:].mean() - slope * xc
        err = t975(n - 2) * float(np.sqrt(res @ res / (n - 2) / (xc @ xc))) * widen(res)
        how = f"{n} single rows"
    area = 4 * np.pi * meta["planet"]["radius"] ** 2
    sec = (t[-1] - t[i0]) * DAY

    def rate(c):
        return (d[c][-1] - d[c][i0]) / sec / area if c in d.dtype.names else 0.0

    cap, q = rate("cum_ice_cap"), rate("cum_qflux")
    stored = rate("energy") + rate("latent_energy") + rate("surface_energy")
    gap = stored - q - cap  # = top less closure residual, the quantity of 9.5.2
    grow = snow = 0.0
    note = ""
    if s["sea_ice"] and not s.get("all_land"):
        if s.get("heightmap"):
            raise SystemExit(f"{run.name}: land with sea ice is not covered")
        if not prev:
            raise SystemExit(f"{run.name}: sea ice: name the previous run")
        p = pathlib.Path(prev)
        tp = np.genfromtxt(p / "diagnostics.csv", delimiter=",", names=True)["time_s"][-1] / DAY
        if abs(tp - t[i0]) > 1.01:
            raise SystemExit(f"{p.name} ends on day {tp:.0f}, the window of {run.name} begins on day {t[i0]:.0f}")
        secp = (t[-1] - tp) * DAY
        grow = RHO_ICE * LF * (state(run, "ice_h", w) - state(p, "ice_h", w)) / secp
        snow = LF * (state(run, "ice_snow", w) - state(p, "ice_snow", w)) / secp
        ml = state(run, "t_ml", w) - state(p, "t_ml", w)
        note = f"; mean ice {state(p, 'ice_h', w):.3f} to {state(run, 'ice_h', w):.3f} m, water {ml:+.3f} K"
    rest = gap + grow + snow + cap
    lit = abs(slope) < 0.02 and abs(gap) <= 0.3
    own = abs(slope) + err < 0.02 and abs(rest) <= 0.3
    mild = abs(slope) < 0.02 and abs(rest) <= 0.3
    yes = {True: "yes", False: "NO"}
    lines.append(f"{run.name}: days {t[i0]:.0f}-{t[-1]:.0f}, {how}; trend {slope:+.4f} +/- {err:.4f} K/yr; top less residual "
          f"{gap:+.3f}; ice {grow:+.3f}, snow {snow:+.3f}, above the cap {cap:+.3f}; rest {rest:+.3f} W/m2{note}\n"
          f"    9.5.2: {yes[lit]}; own check: {yes[own]}; DECIDED rule (own check without the error of the trend): {yes[mild]}")
    if cap > 0.3:
        lines.append(f"    ice removed above a cap at {cap:.2f} W/m2: to be named with the result")
    return None if short else mild, lines


def main():
    planet_gate.argv()
    for arg in sys.argv[1:]:
        run, _, prev = arg.partition(":")
        print("\n".join(check(run, prev)[1]))


if __name__ == "__main__":
    main()
