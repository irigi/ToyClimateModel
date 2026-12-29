#!/usr/bin/env python3
"""Cloud cover and the clouds' net effect by latitude of the planets of the item 5 pair. Information; saved files only; reads no wind.

  python tools/red_star_clouds.py FIGURE.png [ITEM5_FOLDER]

Net effect at the top = (asr - asr_cs) + (olr_cs - olr), W/m2, positive warms. Both halves of the globe are averaged (no land, a round orbit).
Belts are area means over 15 degrees; the spread is the standard deviation of the single years, the halves' gap is north less south.
The Sun's planet is frozen in its years 9 to 13: it is drawn thin, as another state, not as a like for like.
"""
import pathlib
import sys

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from planet_items import Run  # noqa: E402

KEYS = ["clt", "light", "heat", "net", "sic", "ts"]


def bands(path, years):
    r = Run(path)
    out = {}
    pick = r.years[years[0] - 1:years[1]]
    if len(pick) != years[1] - years[0] + 1:
        raise SystemExit(f"{path}: not all of the years {years} are there")
    for c in ("clt", "sic", "ts", "asr", "asr_cs", "olr", "olr_cs"):
        out[c] = np.array([r.map(y, c).mean(axis=1) for y in pick])
    out["light"], out["heat"] = out["asr"] - out["asr_cs"], out["olr_cs"] - out["olr"]
    out["net"] = out["light"] + out["heat"]
    whole = {k: (out[k] * r.w).sum(axis=1) / r.w.sum() for k in KEYS}
    check = np.array([r.grid.mean(r.map(y, "clt")) for y in pick])
    print(f"{path}: largest gap to the area mean of Grid {abs(check - whole['clt']).max():.1e}")
    if abs(check - whole["clt"]).max() > 1e-6:
        raise SystemExit("the weights by latitude do not give the area mean")
    return r.lat, r.w, out, whole


def main():
    folder = pathlib.Path(sys.argv[2] if len(sys.argv) > 2 else "out/info46")
    runs = {"red star, years 16-25 (open)": ("i5_adleo", (16, 25), "tab:red", 2.2),
            "Sun, years 9-13 (frozen)": ("i5_sun", (9, 13), "0.45", 1.1)}
    fig, ax = plt.subplots(1, 3, figsize=(13, 4.2), constrained_layout=True)
    for name, (sub, years, colour, width) in runs.items():
        lat, w, z, whole = bands(folder / sub, years)
        print(f"\n{name}; {len(lat)} latitudes")
        print("belt      " + "".join(f"{k:>9}" for k in KEYS) + "   years' spread, clt and net   north less south, clt and net")
        for lo in range(0, 90, 15):
            n, s = [(lat * g >= lo) & (lat * g < lo + 15) for g in (1, -1)]
            b = n | s

            def m(k, q):
                return (z[k][:, q] * w[q]).sum(axis=1) / w[q].sum()

            print(f"{lo:2d}-{lo + 15:2d}     " + "".join(f"{m(k, b).mean():9.2f}" for k in KEYS)
                  + f"   {m('clt', b).std(ddof=1):8.3f} {m('net', b).std(ddof=1):6.2f}      "
                  + f"{(m('clt', n) - m('clt', s)).mean():8.3f} {(m('net', n) - m('net', s)).mean():6.2f}")
        print("whole     " + "".join(f"{whole[k].mean():9.2f}" for k in KEYS))
        x = np.sin(np.radians(lat))
        ax[0].plot(x, z["clt"].mean(axis=0), color=colour, lw=width, label=name)
        ax[1].plot(x, z["net"].mean(axis=0), color=colour, lw=width, label=name)
        if sub == "i5_adleo":
            ax[2].plot(x, z["light"].mean(axis=0), color="tab:orange", lw=2, label="light (less taken up)")
            ax[2].plot(x, z["heat"].mean(axis=0), color="tab:purple", lw=2, label="heat (less lost)")
            ax[2].plot(x, z["net"].mean(axis=0), color=colour, lw=2, label="net")
            ice = float(np.degrees(np.arcsin(1 - whole["sic"].mean())))
            for a in ax:
                for g in (-1, 1):
                    a.axvline(g * np.sin(np.radians(ice)), color="tab:red", lw=0.8, ls=":")
    ax[0].set(title="Cloud cover", ylim=(0, 1), ylabel="share of the sky")
    ax[1].set(title="Clouds' net effect at the top", ylabel="W/m², positive warms")
    ax[2].set(title="Red star's planet: the two parts", ylim=(-85, 45), ylabel="W/m², positive warms")
    ticks = [-60, -30, -15, 0, 15, 30, 60]
    for a in ax:
        a.set_xticks(np.sin(np.radians(ticks)), [f"{abs(t)}°{'S' if t < 0 else 'N' if t else ''}" for t in ticks])
        a.set_xlim(-1, 1)
        a.grid(alpha=0.3)
        a.legend(fontsize=8, loc="lower center" if a is not ax[1] else "upper center")
    for a in ax[1:]:
        a.axhline(0, color="k", lw=0.8)
    fig.suptitle("Our planets at 82.5 % of 1360 W/m²; dotted: edge of an ice cap of the red star's mean ice area")
    fig.savefig(sys.argv[1], dpi=130)


if __name__ == "__main__":
    main()
