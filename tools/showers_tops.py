"""How often the top of convection moves in columns written by tools/showers_pilot.py (a printout, no limit).

    python tools/showers_tops.py DIR COLUMN SETTING

Counts steps that convect and follow a step that convects. "one level": the top lies in the next layer
(a smooth passage with layer shares). "jump": it moved by two layers or more at once.
That is what a switch between two buoyant layers looks like, but one crossing that moves fast looks the same;
layers that are never or hardly the top between two that often are speak for a switch. Rain is the convective rain of the
steps right after such a move, and its change from the step before.
"""

import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from showers_rows import STARTS, STEPS, file_name  # noqa: E402

HALF = 200  # days judged


def moves(top, rain, sigma):
    """(moves by one layer, jumps, rain after jumps, mean change of rain at jumps, tops)."""
    k = np.where(top > 0, np.abs(top[:, None] - sigma[None, :]).argmin(1), -1)
    both = (k[1:] >= 0) & (k[:-1] >= 0)
    d = np.abs(np.diff(k)) * both
    jump = d >= 2
    return (d == 1).sum(), jump.sum(), rain[1:][jump].sum(), np.abs(np.diff(rain))[jump].mean() if jump.any() else 0.0, k


def main():
    d, column, setting = pathlib.Path(sys.argv[1]), sys.argv[2], sys.argv[3]
    print("| step | start | steps that convect | moves by one layer | jumps, per day | rain in the steps after jumps, share | change of rain at a jump [mm/day] | levels of the top, hPa: share of the convecting steps |")
    print("|---|---|---|---|---|---|---|---|")
    for s in STEPS:
        for i in STARTS:
            name = file_name(column, setting, s, 1e5, i)
            p = np.loadtxt(d / name / "profiles.csv", delimiter=",", skiprows=1)[:, 2]
            with np.load(d / f"{name}.npz") as y:
                top, r = y["conv_top_p"], y["precip_conv"] * 86400
            one, n, w, dr, k = moves(top, r, p)
            on = k[k >= 0]
            tops = ", ".join(f"{p[j] / 100:.0f}: {(on == j).mean():.2f}" for j in np.unique(on) if (on == j).mean() >= 0.005)
            print(f"| {s:g} | {i} | {len(on)} of {len(k)} | {one} | {n}, {n / HALF:.2f} | {w / max(r.sum(), 1e-9):.3f} | {dr:.2f} | {tops} |")


def self_test():
    p = np.array([100.0, 200.0, 300.0, 400.0])
    one, n, w, dr, _ = moves(np.array([100, 200, 400, 0, 100, 100.0]), np.array([1, 2, 5, 0, 1, 1.0]), p)
    assert (one, n, w, dr) == (1, 1, 5.0, 3.0)
    print("self-test passed")


if __name__ == "__main__":
    self_test() if "--self-test" in sys.argv else main()
