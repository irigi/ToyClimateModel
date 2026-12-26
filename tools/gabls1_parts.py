"""Which part of the mixing rule carries the excess (docs/plans/stable-column.md, section 9).

    python3 tools/gabls1_parts.py RUNS PARTS [--figure OUT.png]

RUNS: the runs of section 6 (tools/gabls1_runs.sh), PARTS: those of section 9
(tools/gabls1_parts_runs.sh). Classes and bands are the frozen ones of tools/gabls1_score.py.
"""
import csv
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gabls1_score import BAND, MATTERS, SIGMA, class_fine, class_own, side

LES = {"h": 177.0, "wth": 0.0117, "ustar": 0.287}
RULES = {"C": "Ri_c 0.25 in depth and brake", "H": "Ri_c 0.25 in the depth only", "B": "brake by height", "L": "local law"}


GRID = {"F": (6.25, 10), "F3": (3.125, 5), "F1": (1.5625, 2.5), "O": (None, 10), "O30": (None, 1800)}
OPTIONS = {"": ("", ""), "C": ("ri_crit = 0.25", ""), "H": ("", "depth"), "B": ("", "height"), "L": ("", "local")}


def load(root, rule, grid):
    """The summary of a run, or None if the run left none. Refuses a run made with other options than its name says."""
    name = f"{rule}-{grid}" if rule else grid
    try:
        with open(os.path.join(root, name, "summary.json")) as f:
            r = json.load(f)
    except FileNotFoundError:
        print(f"{name}: no result, the run failed")
        return None
    made = (r["dz"], r["dt"], r["keys"], r.get("rule", None if rule else ""))
    if made != GRID[grid] + OPTIONS[rule]:
        sys.exit(f"{name} was made with {made}, not {GRID[grid] + OPTIONS[rule]}")
    r["wth"] = -r["wth"]  # downward
    sound = r["worst_residual"] < 1e-6 and abs(r["ts_end"] - 262.75) < 1e-9
    # spread of the heat flux from step to step in the ninth hour: a rule that flips on and off shows here
    with open(os.path.join(root, name, "steps.csv")) as f:
        w = [-float(x["wth"]) for x in csv.DictReader(f)][-max(2, round(3600 / r["dt"])):]
    jump = max(abs(x - y) for x, y in zip(w, w[1:]))
    print(f"{name:6s} {r['h']:7.1f} {r['wth']:.5f} {r['ustar']:.4f} {r['angle']:6.2f} {r['obukhov']:7.1f} {r['pblh']:7.1f} {jump:.5f}"
          f" | {r['ts_end']:.6f} {r['worst_residual']:.1e} {'' if sound else 'FAIL'}")
    return r if sound else None


def shift_of(a, b):
    s = {q: abs(a[q] - b[q]) for q in BAND}
    return s, all(s[q] < SIGMA[q] for q in BAND)


def main(old, new, figure):
    print("run          h heat flux    u*  angle Obukhov eq.16's h, largest step-to-step change of the heat flux | end T, worst residual")
    today = {g: load(old, "", g) for g in ("F", "F3", "O", "O30")}
    if not all(today.values()) or not shift_of(today["F"], today["F3"])[1]:
        print("the runs of section 6 are not sound: nothing is read")
        return 1
    code = 0
    fine = {}
    for r, label in RULES.items():
        print(f"\n{r}: {label}")
        x = {g: load(new, r, g) for g in ("F", "F3", "O", "O30")}
        if os.path.exists(os.path.join(new, f"{r}-F1")):
            x["F1"] = load(new, r, "F1")
        if not all(x.values()):
            print("a run failed or is not sound: no class")
            code = 1
            continue
        for g, check in (("F", "F3"), ("F3", "F1")):
            if check not in x:
                print(f"no class yet; make the finer run: tools/gabls1_parts_runs.sh --finer {new} {r}")
                code = code or 2
                break
            shift, met = shift_of(x[g], x[check])
            print(f"|{g} - {check}|:", {q: round(v, 5) for q, v in shift.items()}, "converged" if met else "NOT CONVERGED")
            if met:
                fine[r] = g
                break
        else:
            print("no fine run converged: no class")
        if r not in fine:
            continue
        g = fine[r]
        cls, base = class_fine(x[g], shift)
        print(f"fine ({g}), sides (h, heat flux, u*):", [side(q, x[g][q]) for q in BAND], "->", cls,
              "" if cls == base else f"(without the margin: {base})")
        t = today[g]
        print("share of the excess over the large-eddy mean that is gone:",
              {q: round((t[q] - x[g][q]) / (t[q] - LES[q]), 2) for q in BAND})
        o, t = x["O30"], today["O30"]
        print("O30, sides (heat flux, u*):", [side(q, o[q]) for q in ("wth", "ustar")], "->", class_own(o),
              "| share of the heat flux excess gone:", round((t["wth"] - o["wth"]) / (t["wth"] - LES["wth"]), 2))
        d = {q: o[q] - x["O"][q] for q in MATTERS}
        big = [q for q in d if abs(d[q]) > MATTERS[q]]
        print("step, O30 - O:", {q: round(v, 5) for q, v in d.items()}, "matters: " + ", ".join(big) if big else "does not matter")
    if figure:
        draw(old, new, fine, figure)
    return code


def draw(old, new, fine, path):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np
    from gabls1_reference import DATA, read

    a, s, c, d = (read(DATA, k) for k in ("A_LES", "A_desviacioLES", "C_LES", "C_desviacioLES"))
    fig, ax = plt.subplots(1, 3, figsize=(11, 5.4), sharey=True)
    st = np.interp(a[:, 0], s[:, 0], s[:, 3])
    grey = dict(color="0.78", lw=0)
    ax[0].fill_betweenx(a[:, 0], a[:, 3] - 2 * st, a[:, 3] + 2 * st, **grey)
    ax[1].fill_betweenx(c[:, 0], -1e3 * c[:, 3] - 2e3 * d[:, 3], -1e3 * c[:, 3] + 2e3 * d[:, 3],
                        label="large-eddy models, mean ± 2σ", **grey)
    look = [("today", "black", "-"), ("C", "#D55E00", "--"), ("H", "#E69F00", ":"), ("B", "#009E73", "-."), ("L", "#0072B2", "-")]
    for r, col, ls in look:
        if r != "today" and r not in fine:
            continue
        for grid, panels in (("fine", ax[:2]), ("own", ax[2:])):
            root, name = (old, "F" if grid == "fine" else "O30") if r == "today" else (new, f"{r}-{fine[r] if grid == 'fine' else 'O30'}")
            with open(os.path.join(root, name, "profile.csv")) as f:
                rows = list(csv.DictReader(f))
            p = {k: np.array([float(x[k]) for x in rows]) for k in rows[0]}
            label = "today's rule" if r == "today" else f"{r}: {RULES[r]}"
            kw = dict(color=col, ls=ls, lw=1.8, marker="o" if grid == "own" else None, ms=4)
            if grid == "fine":
                panels[0].plot(p["theta"], p["z_full"], **kw)
                panels[1].plot(-1e3 * p["wth"], p["z_low"], label=label, **kw)
            else:
                panels[0].plot(-1e3 * p["wth"], p["z_low"], **kw)
    ax[2].fill_betweenx(c[:, 0], -1e3 * c[:, 3] - 2e3 * d[:, 3], -1e3 * c[:, 3] + 2e3 * d[:, 3], **grey)
    for x, t, head in zip(ax, ("Potential temperature [K]", "Heat flux downward [10⁻³ K m/s]", "Heat flux downward [10⁻³ K m/s]"),
                          ("fine layers", "fine layers", "our layers, 30 min")):
        x.set_xlabel(t)
        x.set_title(head, loc="left", fontsize=10)
        x.grid(alpha=0.25)
        x.spines[["top", "right"]].set_visible(False)
    ax[0].set(ylim=(0, 650), xlim=(262.5, 268.5), ylabel="Height [m]")
    ax[1].set_xlim(left=-0.5)
    ax[2].set_xlim(left=-0.5)
    fig.suptitle("GABLS1 with other mixing rules, mean of the ninth hour", x=0.06, ha="left")
    fig.tight_layout(rect=(0, 0.1, 1, 1))
    fig.legend(*ax[1].get_legend_handles_labels(), frameon=False, ncol=3, loc="lower center")
    fig.savefig(path, dpi=130)


if __name__ == "__main__":
    args = sys.argv[1:]
    fig = args[args.index("--figure") + 1] if "--figure" in args else None
    sys.exit(main(args[0], args[1], fig))
