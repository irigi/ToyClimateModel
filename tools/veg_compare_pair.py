#!/usr/bin/env python3
"""Two vegetation runs side by side against Ramankutty & Foley (1999), with the same rules as
tools/veg_compare.py (imported, not copied). Written 2026-12-20 for the owner's ruling (3) of
2026-12-19: the T21 trials with tree_form = "brovkin1997" (default) and "gdd_a11", unscored.

    .venv/bin/python -I tools/veg_compare_pair.py RUN_A RUN_B --trunc 21 --fig out.png \
        [--labels A B] [--title ...]

Prints, per class, the share of the reference class that each run gets right (area x land
fraction weights, ice left out) and the land where the two runs differ, by pair of classes and
by latitude band.
"""
import argparse
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import veg_compare as vc  # noqa: E402

BANDS = [(-90, -30), (-30, -10), (-10, 10), (10, 30), (30, 50), (50, 90)]


def lats(nlat):
    x, _ = np.polynomial.legendre.leggauss(nlat)
    return np.degrees(np.arcsin(x[::-1]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run_a")
    ap.add_argument("run_b")
    ap.add_argument("--trunc", type=int, default=21)
    ap.add_argument("--labels", nargs=2, default=["A", "B"])
    ap.add_argument("--fig")
    ap.add_argument("--title", default="")
    a = ap.parse_args()
    d = vc.ROOT / "reference" / "derived" / f"t{a.trunc}"
    ref = np.load(d / "potveg_class.npy").astype(int)
    ref_open = np.load(d / "potveg_class_open_desert.npy").astype(int)
    models = []
    for run in (a.run_a, a.run_b):
        f, ff = vc.last(run, "treefrac")
        v, _ = vc.last(run, "vegfrac")
        land, _ = vc.last(run, "land")
        out, model = vc.compare(f, v, land, ref, ref_open)
        models.append((out, model, ff))
    land = vc.last(a.run_a, "land")[0]
    nlat, nlon = land.shape
    w = vc.gaussian_weights(nlat, nlon) * land
    m = (land > 0) & (ref > 0)
    tot = w[m].sum()
    print("per reference class: share of its area the run gets right (%)")
    print(f"  {'class':>8} {'ref % land':>10} " + " ".join(f"{x:>12}" for x in a.labels))
    for i, n in enumerate(vc.NAMES):
        sel = m & (ref == i + 1)
        hits = [w[sel & (mod == i + 1)].sum() / w[sel].sum() * 100 for _, mod, _ in models]
        print(f"  {n:>8} {w[sel].sum() / tot * 100:10.1f} " + " ".join(f"{h:12.1f}" for h in hits))
    for lab, (out, _, ff) in zip(a.labels, models):
        print(f"  {lab}: agreement {out['agreement']:.1f} % ({ff})")
    ma, mb = models[0][1], models[1][1]
    diff = m & (ma != mb)
    print(f"land where the two runs differ: {w[diff].sum() / tot * 100:.1f} % of compared land")
    for i, ni in enumerate(vc.NAMES):
        for j, nj in enumerate(vc.NAMES):
            if i != j:
                s = w[diff & (ma == i + 1) & (mb == j + 1)].sum() / tot * 100
                if s > 0:
                    print(f"  {a.labels[0]} {ni} -> {a.labels[1]} {nj}: {s:.2f} %")
    la = lats(nlat)[:, None] * np.ones((1, nlon))
    for lo, hi in BANDS:
        b = m & (la >= lo) & (la < hi)
        if w[b].sum() == 0:
            continue
        sa = w[b & (ma == ref)].sum() / w[b].sum() * 100
        sb = w[b & (mb == ref)].sum() / w[b].sum() * 100
        dd = w[b & diff].sum() / w[b].sum() * 100
        print(f"  lat {lo:+4d}..{hi:+4d}: {w[b].sum() / tot * 100:5.1f} % of land; agreement "
              f"{a.labels[0]} {sa:5.1f}, {a.labels[1]} {sb:5.1f}; differ {dd:5.1f} %")
    if a.fig:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        from matplotlib.colors import ListedColormap
        cm = ListedColormap(["#ffffff", "#1b7837", "#c2a83e", "#e0c9a6"])
        roll = lambda x: np.roll(x, nlon // 2, axis=1)  # noqa: E731
        fig, axs = plt.subplots(2, 2, figsize=(14, 7), constrained_layout=True)
        panels = [
            (axs[0, 0], np.where(land > 0, ma, 0), f"{a.labels[0]}: {models[0][0]['agreement']:.1f} %"),
            (axs[0, 1], np.where(land > 0, mb, 0), f"{a.labels[1]}: {models[1][0]['agreement']:.1f} %"),
            (axs[1, 0], np.where(land > 0, ref, 0), "Ramankutty & Foley (1999), ice left out"),
        ]
        for ax, x, t in panels:
            ax.imshow(roll(x), cmap=cm, vmin=-0.5, vmax=3.5, extent=[-180, 180, -90, 90],
                      aspect="auto", interpolation="nearest")
            ax.set_title(t)
        # differences: 1 only A right, 2 only B right, 3 both wrong but different
        code = np.full(land.shape, np.nan)
        code[diff & (ma == ref)] = 1
        code[diff & (mb == ref)] = 2
        code[diff & (ma != ref) & (mb != ref)] = 3
        code[m & ~diff] = 0
        axs[1, 1].imshow(roll(code), cmap=ListedColormap(["#eeeeee", "#2166ac", "#b2182b", "#555555"]),
                         vmin=-0.5, vmax=3.5, extent=[-180, 180, -90, 90], aspect="auto",
                         interpolation="nearest")
        axs[1, 1].set_title(f"differ: blue only {a.labels[0]} right, red only {a.labels[1]} right, "
                            "dark both wrong; grey same", fontsize=9)
        h = [plt.Rectangle((0, 0), 1, 1, color=cm(i)) for i in (1, 2, 3)]
        fig.legend(h, vc.NAMES, loc="outside lower center", ncol=3)
        fig.suptitle(a.title + " (equilibrium of the asynchronous coupling, not a transient; unscored)")
        fig.savefig(a.fig, dpi=90)


if __name__ == "__main__":
    main()
