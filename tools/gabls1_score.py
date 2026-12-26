"""Classes of the stable column runs by the frozen rule (docs/plans/stable-column.md, section 6).

    python3 tools/gabls1_score.py RUNS [--figure OUT.png]

RUNS holds one folder per run, written by crates/toyclim-core/examples/gabls1.rs through
tools/gabls1_runs.sh. The bands are the published large-eddy mean +- 2 standard deviations; they were
frozen before the first run and stand here only as a copy.
"""
import csv
import json
import os
import sys

BAND = {"h": (145.0, 209.0), "wth": (0.0085, 0.0149), "ustar": (0.245, 0.329)}
SIGMA = {"h": 16.0, "wth": 0.0016, "ustar": 0.021}
MATTERS = {"wth": 0.0032, "ustar": 0.042, "angle": 6.0}
OPERATIONAL = {"h": (285.0, 483.0), "wth": (0.013, 0.027), "ustar": (0.29, 0.36)}
ORDER = ["F", "F3", "F1", "F-g0", "F-h0", "G25", "G50", "G100", "O", "O15", "O30"]
TOO_MUCH, TOO_LITTLE, INSIDE, UNDECIDED = "too much", "too little", "inside", "undecided"


def side(q, x):
    lo, hi = BAND[q]
    return -1 if x < lo else 1 if x > hi else 0


def rule(sides, need):
    """`need` quantities on one side and none on the other; all inside; else undecided."""
    high, low = sides.count(1), sides.count(-1)
    if high == low == 0:
        return INSIDE
    if high >= need and low == 0:
        return TOO_MUCH
    if low >= need and high == 0:
        return TOO_LITTLE
    return UNDECIDED


def class_fine(r, shift):
    """Fine run by h, heat flux and u*, undecided if moving one of them by its |F - F3| changes the class."""
    q = list(BAND)
    base = rule([side(k, r[k]) for k in q], 2)
    for moved in q:
        for s in (-1, 1):
            if rule([side(k, r[k] + s * shift[k] * (k == moved)) for k in q], 2) != base:
                return UNDECIDED, base
    return base, base


def class_own(r):
    return rule([side(k, r[k]) for k in ("wth", "ustar")], 1)


def load(root):
    runs = {}
    for n in ORDER:
        if n == "F1" and not os.path.exists(os.path.join(root, n)):
            continue  # made only if F and F3 are too far apart
        with open(os.path.join(root, n, "summary.json")) as f:
            r = json.load(f)
        r["wth"] = -r["wth"]  # downward
        runs[n] = r
    return runs


def main(root, figure):
    r = load(root)
    print("run    layers      h   heat flux    u*    angle   Obukhov  scheme's h | end T, worst residual")
    for n, x in r.items():
        print(f"{n:6s} {x['layers']:4d} {x['h']:9.1f} {x['wth']:.5f} {x['ustar']:.4f} {x['angle']:7.2f} {x['obukhov']:8.1f}"
              f" {x['pblh']:9.1f} | {x['ts_end']:.6f} {x['worst_residual']:.1e}")
    ok = all(x["worst_residual"] < 1e-6 and abs(x["ts_end"] - 262.75) < 1e-9 for x in r.values())
    print("energy and ground temperature:", "pass" if ok else "FAIL, nothing below may be read")
    if not ok:
        return 1
    fine = None
    for name, check in (("F", "F3"), ("F3", "F1")):
        if check not in r:
            print("make the finer run: tools/gabls1_runs.sh --finer", root)
            break
        shift = {q: abs(r[name][q] - r[check][q]) for q in BAND}
        met = all(shift[q] < SIGMA[q] for q in BAND)
        print(f"|{name} - {check}|:", {q: round(v, 5) for q, v in shift.items()}, "converged" if met else "NOT CONVERGED")
        if met:
            fine = name
            break
    if fine:
        f = r[fine]
        cls, base = class_fine(f, shift)
        print(f"{fine} as F, sides (h, heat flux, u*):", [side(q, f[q]) for q in BAND], "->", cls, "" if cls == base else f"(without the margin: {base})")
        print("F within the operational models of 2003:", {q: OPERATIONAL[q][0] <= f[q] <= OPERATIONAL[q][1] for q in BAND})
    for n in ("O", "O30"):
        print(f"{n}, sides (heat flux, u*):", [side(q, r[n][q]) for q in ("wth", "ustar")], "->", class_own(r[n]))
    for name, a, b in (("grid, O - F", "O", fine), ("step, O30 - O", "O30", "O")):
        if b is None:
            print(f"{name}: no accepted fine run, not said")
            continue
        d = {q: r[a][q] - r[b][q] for q in MATTERS}
        big = [q for q in d if abs(d[q]) > MATTERS[q]]
        print(f"{name}:", {q: round(v, 5) for q, v in d.items()}, "matters: " + ", ".join(big) if big else "does not matter")
    if figure:
        draw(root, figure)
    return 0 if fine else 2


def draw(root, path):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np

    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from gabls1_reference import DATA, read

    a, s, c, d = (read(DATA, k) for k in ("A_LES", "A_desviacioLES", "C_LES", "C_desviacioLES"))
    fig, ax = plt.subplots(1, 3, figsize=(11, 5.2), sharey=True)
    wind = np.hypot(a[:, 1], a[:, 2])
    # spread of the speed from that of its two parts, taken as independent (only they are published)
    su, sv = (np.interp(a[:, 0], s[:, 0], s[:, i]) for i in (1, 2))
    sw = np.hypot(a[:, 1] * su, a[:, 2] * sv) / wind
    st = np.interp(a[:, 0], s[:, 0], s[:, 3])
    grey = dict(color="0.75", lw=0)
    ax[0].fill_betweenx(a[:, 0], wind - 2 * sw, wind + 2 * sw, **grey)
    ax[1].fill_betweenx(a[:, 0], a[:, 3] - 2 * st, a[:, 3] + 2 * st, **grey)
    ax[2].fill_betweenx(c[:, 0], -1e3 * c[:, 3] - 2e3 * d[:, 3], -1e3 * c[:, 3] + 2e3 * d[:, 3],
                        label="large-eddy models, mean ± 2σ", **grey)
    look = {"F": ("#0072B2", "-", "F: fine layers, 10 s"), "O": ("#D55E00", "--", "O: our layers, 10 s"),
            "O30": ("#009E73", ":", "O30: our layers, 30 min")}
    for n, (col, ls, label) in look.items():
        with open(os.path.join(root, n, "profile.csv")) as f:
            p = {k: np.array([float(x[k]) for x in rows]) for rows in [list(csv.DictReader(f))] for k in rows[0]}
        m = "o" if n != "F" else None
        kw = dict(color=col, ls=ls, marker=m, ms=5, lw=1.8)
        ax[0].plot(np.hypot(p["u"], p["v"]), p["z_full"], **kw)
        ax[1].plot(p["theta"], p["z_full"], **kw)
        ax[2].plot(-1e3 * p["wth"], p["z_low"], label=label, **kw)
    for x, t in zip(ax, ("Wind [m/s]", "Potential temperature [K]", "Heat flux downward [10⁻³ K m/s]")):
        x.set_xlabel(t)
        x.grid(alpha=0.25)
        x.spines[["top", "right"]].set_visible(False)
    ax[0].set(ylim=(0, 650), xlim=(0, 11), ylabel="Height [m]")
    ax[1].set_xlim(262.5, 268.5)
    ax[2].set_xlim(left=-0.5)
    fig.suptitle("GABLS1, mean of the ninth hour", x=0.06, ha="left")
    fig.tight_layout(rect=(0, 0.06, 1, 1))
    fig.legend(*ax[2].get_legend_handles_labels(), frameon=False, ncol=4, loc="lower center")
    fig.savefig(path, dpi=130)


if __name__ == "__main__":
    args = sys.argv[1:]
    fig = args[args.index("--figure") + 1] if "--figure" in args else None
    sys.exit(main(args[0], fig))
