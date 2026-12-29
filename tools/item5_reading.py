#!/usr/bin/env python3
"""P7 item 5, information pair: numbers beside the frozen rule (tools/planet_items.py item5), no verdict.

  python tools/item5_reading.py OUT FIGURE.png          OUT = out/info46

1. The red star's ten-year trend for every end year, with its 95 % error; the same years as an exponential approach.
2. Surface albedo of the frozen planet (from the daily surface fluxes) and what Shields et al. (2013, p. 10) values would change.
3. Upper estimate, year by year, of the extra sunlight the Sun's planet would take up with the paper's albedo, against its loss at the top.
"""
import pathlib
import sys

import matplotlib
import matplotlib.ticker
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from planet_items import DAY, Run  # noqa: E402
from thai_hab1 import summary  # noqa: E402

OURS = np.array([[0.73, 0.33], [0.96, 0.68]])  # bare ice, snow; visible, near-infrared (surface/albedo.rs, dry)
PAPER = np.array([[0.67, 0.30], [0.80, 0.68]])  # Shields et al. (2013), p. 10
# Shields et al. (2013), Fig. 8, p. 51, read from the drawing (about 1 K, 1 degree): per cent of 1360 W/m2, T_s, ice line
FIG8 = {"i5_sun": [(80, 208.5, 0), (85, 212, 0)], "i5_adleo": [(80, 260.5, 29), (85, 278.5, 47)]}


def field(year, name, nlat):
    x = np.load(year / "restart" / f"grid_{name}.npy").ravel()
    return (x.view(float) if np.iscomplexobj(x) else x).reshape(nlat, -1)


def read(path):
    r = Run(path)
    n = len(r.years)
    k = np.clip(((r.diag["time_s"] / DAY - 1e-6) // r.block).astype(int), 0, n - 1)

    def day(c):
        return np.array([r.diag[c][k == i].mean() for i in range(n)])

    def mean(c):
        return r.per_year(lambda y: r.grid.mean(r.map(y, c)))

    out = {"run": r, "ts": mean("ts"), "ice": mean("sic"), "toa": mean("asr") - mean("olr"), "rsdt": mean("rsdt"), "olr": mean("olr"), "asr": mean("asr")}
    out["rsds"] = day("rsds")
    out["taken"] = day("sfc_net") - day("rlds") + day("rlus") + day("shf") + day("lhf")  # sunlight absorbed at the surface
    out["alb"] = 1 - out["taken"] / out["rsds"]
    out["lit_ice"] = r.per_year(lambda y: r.grid.mean(r.map(y, "sic") * r.map(y, "rsdt")))  # sunlight above ice

    def cover(y):
        s = field(y, "ice_snow", len(r.w))
        lit = r.map(y, "rsdt") * r.map(y, "sic")
        return r.grid.mean(lit * s / (s + 6.6)) / r.grid.mean(lit)

    out["snow"] = r.per_year(cover)
    return out


def main():
    root = pathlib.Path(sys.argv[1])
    s, m = read(root / "i5_sun"), read(root / "i5_adleo")
    for name, x in (("i5_sun", s), ("i5_adleo", m)):
        half = np.interp(82.5, [p[0] for p in FIG8[name]], [p[1] for p in FIG8[name]])
        line = np.degrees(np.arcsin(1 - x["ice"][-1]))
        print(f"{name}: last year T_s {x['ts'][-1]:.2f} K (paper, between its points: {half:.0f}), ice {x['ice'][-1]:.3f} = a cap down to "
              f"{line:.0f} deg (paper {np.interp(82.5, [80, 85], [p[2] for p in FIG8[name]]):.0f}), sunlight taken {x['asr'][-1]:.1f}, heat lost {x['olr'][-1]:.1f}, "
              f"top {x['toa'][-1]:+.2f} W/m2; surface albedo {x['alb'][-1]:.3f}")

    print("\nRed star, ten-year trend by end year [K/yr], 95 % error, mean of top balance over the ten years")
    n = len(m["ts"])
    ends = np.arange(10, n + 1)
    tr = np.array([summary(m["ts"][e - 10 : e])[2:4] for e in ends])
    for e, (a, b) in zip(ends, tr):
        print(f"  {e:2d}: {a:+.4f} +/- {b:.4f}   {m['toa'][e - 10 : e].mean():+.2f}")
    a, b = summary(m["ts"][-5:])[2:4]
    print(f"  last five years alone: {a:+.4f} +/- {b:.4f}")
    t = np.arange(1, n + 1.0)
    best = None
    for tau in np.arange(1, 40, 0.1):
        g = np.stack([np.ones(n), -np.exp(-t / tau)], 1)
        c, *_ = np.linalg.lstsq(g, m["ts"], rcond=None)
        q = ((m["ts"] - g @ c) ** 2).sum()
        if best is None or q < best[0]:
            best = q, tau, c
    q, tau, c = best
    sd = np.sqrt(q / (n - 3))
    fit = lambda x: c[0] - c[1] * np.exp(-x / tau)  # noqa: E731
    model = np.array([summary(fit(np.arange(e - 9.0, e + 1)))[2] for e in range(10, 36)])
    print(f"  approach: end {c[0]:.2f} K, time {tau:.1f} years, scatter {sd:.3f} K; scatter of a ten-year trend {sd / np.sqrt(82.5):.4f} K/yr; "
          f"trend of the smooth curve in years 24, 25, 26, 30: {model[14]:.4f}, {model[15]:.4f}, {model[16]:.4f}, {model[20]:.4f}")

    cov = s["snow"][-1]
    ours, paper = (np.array([1 - cov, cov]) @ x for x in (OURS, PAPER))
    vis = (s["alb"][-1] - ours[1]) / (ours[0] - ours[1])
    a_paper = vis * paper[0] + (1 - vis) * paper[1]
    print(f"\nFrozen planet: snow on {cov:.2f} of the ice (by sunlight), so visible share at the ground {vis:.2f} (derived); albedo {s['alb'][-1]:.3f}, "
          f"with the paper's values {a_paper:.3f}: {(s['alb'][-1] - a_paper) * s['rsds'][-1]:+.1f} W/m2 at the ground")
    # upper estimate: every ice cell snow covered or bare, whichever changes more; ice in winter counts with the year's
    # sunlight; the air passes as much light as over the frozen planet
    more = max((OURS - PAPER) @ [vis, 1 - vis])
    passed = s["rsds"][-1] / s["rsdt"][-1]
    extra = s["lit_ice"] * passed * more
    print(f"Sun's planet, W/m2: loss at the top, upper estimate of the extra sunlight (albedo step {more:.3f}, light passed {passed:.2f})")
    for i in range(len(extra)):
        print(f"  year {i + 1:2d}: {-s['toa'][i]:5.1f}  {extra[i]:5.1f}")
    print(f"  sums, years 1 to 7: {-s['toa'][:7].sum():.0f} and {extra[:7].sum():.0f}")
    vm = 0.054  # AD Leo above the air (tools/star_spectra.py); at the ground more, so 0.10 is tried too
    for v in (vm, 0.10):
        step = max((OURS - PAPER) @ [v, 1 - v])
        print(f"Red star, visible share {v}: albedo step at most {step:.3f}, extra at most {m['lit_ice'][-1] * m['rsds'][-1] / m['rsdt'][-1] * step:.2f} W/m2 "
              f"({m['lit_ice'][-1] * passed * step:.2f} with the frozen planet's clear air)")

    ink, soft, grid, blue, red = "#191919", "#666666", "#e7e7e7", "#257de0", "#dc3c3d"
    plt.rcParams.update({"font.size": 9, "axes.edgecolor": soft, "text.color": ink, "axes.labelcolor": soft, "xtick.color": soft, "ytick.color": soft})
    fig, ax = plt.subplots(2, 2, figsize=(10, 7.4), constrained_layout=True)
    ys, ym = np.arange(1, len(s["ts"]) + 1), np.arange(1, n + 1)
    p = ax[0, 0]
    p.plot(ys, s["ts"], color=blue, lw=2, label="Sun")
    p.plot(ym, m["ts"], color=red, lw=2, label="red star (AD Leo)")
    p.axhline(210, color=blue, lw=1, ls=(0, (5, 4)))
    p.axhline(270, color=red, lw=1, ls=(0, (5, 4)))
    p.text(25, 271.5, "paper, red star: about 270 K", ha="right", color=soft)
    p.text(25, 211.5, "paper, Sun: about 210 K", ha="right", color=soft)
    p.legend(frameon=False, loc="center right")
    p.set(title="Surface temperature, yearly mean [K]", xlabel="year", ylim=(200, 295))
    p = ax[0, 1]
    p.plot(ys, 100 * s["ice"], color=blue, lw=2)
    p.plot(ym, 100 * m["ice"], color=red, lw=2)
    p.axhline(99, color=soft, lw=1, ls=":")
    p.text(13.4, 95, "Sun: at least 99 % in years 9 to 13", va="top")
    p.text(25, 10, "red star: 6 %", ha="right")
    p.set(title="Ice cover, yearly mean [% of the planet]", xlabel="year", ylim=(0, 104))
    p = ax[1, 0]
    p.axhspan(-0.02, 0.02, color=grid, lw=0)
    p.errorbar(ends, tr[:, 0], yerr=tr[:, 1], color=red, lw=2, elinewidth=1, marker="o", ms=5)
    p.plot(np.arange(10, 31), model[:21], color=soft, lw=1.2, ls="--")
    p.text(30, 0.034, "smooth approach\n(fitted, dashed)", ha="right", color=soft)
    p.text(10, 0.005, "limit ±0.02", color=soft, va="center")
    p.set(title="Red star: trend over the last ten years [K per year]", xlabel="last year of the ten", ylim=(-0.03, 0.42))
    p = ax[1, 1]
    p.plot(ys, -s["toa"], color=ink, lw=2, label="heat the planet loses at the top (measured)")
    p.plot(ys, extra, color=ink, lw=2, ls="--", label="extra sunlight with the paper's albedo (upper estimate)")
    p.axvline(8.5, color=soft, lw=1, ls=":")
    p.text(8.7, 1, "frozen over", color=soft)
    p.legend(frameon=False, loc="upper left")
    p.set(title="Sun's planet: heat lost, and extra light [W/m²]", xlabel="year", ylim=(0, 40))
    for p in ax.flat:
        p.spines[["top", "right"]].set_visible(False)
        p.grid(axis="y", color=grid, lw=0.6)
        p.set_axisbelow(True)
        p.xaxis.set_major_locator(matplotlib.ticker.MaxNLocator(integer=True))
    fig.suptitle("Item 5, information pair at 1122 W/m² (82.5 %), our ice and snow; not the judged run", x=0.01, ha="left")
    fig.savefig(sys.argv[2], dpi=110)


if __name__ == "__main__":
    main()
