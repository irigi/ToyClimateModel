#!/usr/bin/env python3
"""THAI Ben 1 with 12 h smoothing against the judged run (docs/plans/investigation-dry-planet.md, section J; question 328). Information only.

    python tools/ben1_tau12.py read RUN JUDGED TERMS54
    python tools/ben1_tau12.py selftest"""
import json
import pathlib
import sys

import numpy as np

from ben1_budget import load_ours, rows, weights
from ben1_few_band import LIMIT, RANGE, cold, settled
from item7_drift import fit
from made_energy_restart import Trans, one


def noise(run):
    """Error (1 s.e.) of the mean T_s of days 366 to 1098 from its 13 rows: scatter about their line, widened for the memory of neighbouring rows."""
    d = np.genfromtxt(pathlib.Path(run) / "diagnostics.csv", delimiter=",", names=True)
    x, y = d["time_s"] / 86400, d["ts"]
    m = x > 365.5
    assert m.sum() == 13 and abs(x[-1] - 1098) < 0.01, "needs the full run with its 61-day rows"
    s, e, _ = fit(x[m], y[m])
    return e * np.sqrt(((x[m] - x[m].mean()) ** 2).sum() / m.sum())  # error of a line's slope -> error of its mean


def word(new, old, sig):
    move = new - old
    toward = move if new < old and old > RANGE[1] else -move if new > old and old < RANGE[0] else 0.0
    toward = abs(toward)
    if toward > 2.0 and toward > sig:
        return "a share"
    if toward == 0.0 and abs(move) > sig:
        return "the wrong way"
    return "not shown"


def state(run):
    """Air temperature of the restart (day 1098) on the grid: coldest layer [K], share of the air below 150 K [%]."""
    run = pathlib.Path(run)
    j = json.loads((run / "meta.json").read_text())
    lat, n = np.array(j["grid"]["lat"]), len(j["grid"]["lon"])
    T = Trans(j["truncation"], np.sin(lat), np.array(j["grid"]["weights"]), n)
    z = np.array([np.load(run / f"restart/curr_tmp_{k:03d}.npy").ravel() for k in range(len(j["sigma"]))])
    z = z if np.iscomplexobj(z) else z[:, ::2] + 1j * z[:, 1::2]
    t = T.syn(z) + j["planet"]["t_ref"]
    saved = sorted((run / "fields").glob("t_[0-9]*.npy"))
    if saved:  # the run saved its air temperature: the restart must give the same
        d = np.abs(t - np.load(saved[-1])).max()
        assert d < 0.01, f"restart and saved temperature differ by {d} K"
    w, _ = weights(np.degrees(lat), np.arange(n) * 360.0 / n, 180.0)
    return t.min(), 100 * ((t < LIMIT) * np.diff(j["config"]["sigma_half"])[:, None, None] * w).sum()


def read(run, judged, terms):
    R = {"12 h": run, "judged, 2.4 h": judged, "54 terms, 2.4 h": terms}
    Q = {n: rows(*load_ours(p)) for n, p in R.items()}
    new, old = (Q[n]["globe"]["ts"] for n in list(R)[:2])
    e = [noise(p) for p in (run, judged)]
    sig = 2 * np.hypot(*e)
    print(f"judged mean T_s (days 366 to 1098): {new:.2f} K against {old:.2f} K, moved {new - old:+.2f} K; significance {sig:.2f} K (two errors; {e[0]:.2f} and {e[1]:.2f}); range {RANGE[0]} to {RANGE[1]} K")
    print(f"BY THE LIMITS: {word(new, old, sig)}")
    if new < RANGE[0]:
        print(f"NOTE: the mean lies {RANGE[0] - new:.2f} K below the range; the word speaks of the direction and size of the move only")
    print(f"\n{'':16s}{'globe':>8s}{'day':>8s}{'night':>8s}{'coldest':>9s}{'OLR':>8s}{'ASR':>8s} | made, whole run | smoothing, last state | last 366 days: trend K, OLR - ASR | day 1098: coldest air K, air < 150 K %")
    for n, p in R.items():
        q, s = Q[n], settled(p)
        c = json.loads((pathlib.Path(p) / "run_health.json").read_text())["closure"]["energy_atm_W_m2"]
        t, k, _, _ = one(p)
        a, b = state(p)
        print(f"{n:16s}{q['globe']['ts']:8.2f}{q['day']['ts']:8.2f}{q['night']['ts']:8.2f}{q['globe']['min']:9.2f}{q['globe']['olr']:8.2f}{q['globe']['asr']:8.2f} | {c:+15.3f} | {t + k:+21.3f} | {s[0]:+.2f}, {s[1]:+.2f} {'settled' if abs(s[0]) <= 1 and abs(s[1]) <= 1 else 'NOT settled'} | {a:.1f}, {b:.3f}")
    print("\nsnapshots of the 12 h run:")
    cold(run)


def selftest():
    assert word(225.0, 228.3, 0.5) == "a share" and word(227.0, 228.3, 0.5) == "not shown" and word(225.0, 228.3, 4.0) == "not shown"
    assert word(229.0, 228.3, 0.5) == "the wrong way" and word(228.5, 228.3, 0.5) == "not shown"
    print("selftest passed")


if __name__ == "__main__":
    selftest() if sys.argv[1] == "selftest" else read(*sys.argv[2:])
