#!/usr/bin/env python3
"""Item 7 at 54 degrees with [clouds] low_cloud = "rh" against the control (information only).

Usage: tools/tilt_low_cloud.py RUN CONTROL [--first PIECE] [--settled yes|no] [--fig PNG]
RUN: the last piece; PIECE: the first piece of the run (its year 1 gives the push). Rules, words and definitions:
docs/plans/investigation-dry-planet.md, section R. Bands take both hemispheres together (tools/tilt_budget.py).
"""
import argparse
from pathlib import Path

import numpy as np

import tilt_budget as tb

FACTOR = 2.8    # significant: more than this many se
SHARE = 4.05    # K, a quarter of the control's 16.2
WARM = 2.0      # K, change of the mean temperature that is named with the word
ICE = 0.01      # yearly ice cover of a row
PUSH = 2.0      # W m-2, smallest uneven push
YEAR = 360 * 86400.0
EQ, POLE = tb.BANDS[0], tb.BANDS[-1]


def significant(d, se):
    return bool(abs(d) > FACTOR * se)  # false for nan


def word(d, se, dtg, ice, settled):
    """Question 361."""
    if not settled:
        return "not settled"
    if ice > ICE:
        return "cannot be told, ice"
    if not significant(d, se):
        w = "not shown"
    elif d <= -SHARE:
        w = "a share"
    elif d >= SHARE:
        w = "the wrong way"
    else:
        w = f"less than a quarter ({'falls' if d < 0 else 'grows'})"
    return w + (f", on a planet {abs(dtg):.1f} K {'colder' if dtg < 0 else 'warmer'}" if abs(dtg) >= WARM else "")


def place(dp, de, dg, u, d):
    """Question 362: where the push came from; d = change of the contrast."""
    if abs(dp - de) < u:
        return "no uneven push: the changed mean temperature, or the answer of the air"
    if (dp - de) * d < 0:
        return "cannot be told"
    p, e = abs(dp - dg), abs(de - dg)
    return "from the poles" if p >= 2 * e else "from the equator" if e >= 2 * p else "from both"


def blocks(y):
    """se of the mean of ten yearly values from five blocks of two years."""
    b = np.asarray(y, float).reshape(5, 2).mean(1)
    return b.std(ddof=1) / 5 ** 0.5


def contrast(x):
    """Item 7: two outermost rows less the two at the equator (rows north first)."""
    n = x.shape[-1]
    return 0.5 * (x[..., 0] + x[..., -1]) - 0.5 * (x[..., n // 2 - 1] + x[..., n // 2])


def yearly(path, t_end):
    """Zonal means of the weather stream by year of 360 days counted back from t_end: name -> (10, nlat)."""
    w = Path(path) / "weather"
    import json
    files = sorted((w / "time").glob("*.npy"))
    t = np.concatenate([np.load(f) for f in files])
    k = np.ceil((t - (t_end - 10 * YEAR)) / YEAR - 1e-9).astype(int) - 1  # a sample at the end of a year belongs to it
    n = np.bincount(k, minlength=10)
    assert k.min() == 0 and k.max() == 9 and n.min() == n.max() == 288, f"samples per year {n}"
    out = {}
    for f in json.loads((w / "weather.json").read_text())["fields"]:
        x = np.concatenate([np.load(w / f["name"] / g.name).astype(float).mean(-1) for g in files]) / f["scale"] + f["offset"]
        out[f["name"]] = np.array([x[k == i].mean(0) for i in range(10)])
    return out


class Piece(tb.Run):
    def __init__(self, path):
        super().__init__(54.0, path)
        self.load_restarts()
        self.annual_budget()
        c = self.path / "climatology"
        for v in ("olr_cs", "asr_cs", "cll", "clm", "clh", "clwvi", "sfc_net", "shf", "lhf", "rlds", "rlus", "rsds"):
            self.ann[v] = np.load(c / f"mean_{v}.npy").astype(float).mean(-1)
        self.cl = np.load(c / "mean_cl.npy").astype(float).mean(-1)
        self.y = yearly(self.path, self.diag["time_s"][-1])

    def bands(self, x):
        return np.array([tb.band(x, self.lat, self.w, *b) for b in tb.BANDS])

    def pe(self, x):
        return tb.band(x, self.lat, self.w, *POLE) - tb.band(x, self.lat, self.w, *EQ)

    def terms(self):
        """Yearly heat account per row [W m-2]; the terms sum to zero."""
        a = self.ann
        return {"sunlight, clear sky": a["asr_cs"], "clouds, sunlight": a["asr"] - a["asr_cs"], "longwave, clear sky": -a["olr_cs"],
                "clouds, longwave": a["olr_cs"] - a["olr"], "transport": self.conv, "storage and residual": -(self.sto - self.capz + self.closure)}


def self_test():
    assert word(-5, 0.3, 0.1, 0, True) == "a share" and word(5, 0.3, 0.1, 0, True) == "the wrong way"
    assert word(-5, 2, 0.1, 0, True) == word(-5, np.nan, 0, 0, True) == "not shown"
    assert word(-4.04, 0.3, 0, 0, True) == "less than a quarter (falls)" and word(-4.05, 0.3, 0, 0, True) == "a share"
    assert word(1, 0.3, -2, 0, True) == "less than a quarter (grows), on a planet 2.0 K colder"
    assert word(-5, 0.3, 0, 0.02, True) == "cannot be told, ice" and word(-5, 0.3, 0, 0, False) == "not settled"
    assert place(-10, -1, -2, 2, -5) == "from the poles" and place(0, 10, 1, 2, -5) == "from the equator"
    assert place(-5, 5, 0, 2, -5) == "from both" and place(5, -5, 0, 2, -5) == "cannot be told"
    assert place(-10, -9, -9, 2, -5).startswith("no uneven push")
    assert abs(blocks([0, 0, 1, 1, 2, 2, 3, 3, 4, 4]) - (2.5 / 5) ** 0.5) < 1e-12
    x = np.zeros(32)
    x[[0, 31]], x[[15, 16]] = 10, 4
    assert contrast(x) == 6
    print("self-test passed")


def table(names, c, r, f="{:9.2f}"):
    for n, x, y in zip(names, c, r):
        print(f"  {n:<22}" + "  ".join(f.format(v) for v in (x, y, y - x)))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run", nargs="?")
    ap.add_argument("control", nargs="?")
    ap.add_argument("--first")
    ap.add_argument("--settled", choices=("yes", "no"))
    ap.add_argument("--fig")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    if not (a.run and a.control and a.settled):
        ap.error("RUN, CONTROL and --settled are needed")
    r, c = Piece(a.run), Piece(a.control)
    names = [f"{lo}-{hi} deg" for lo, hi in tb.BANDS]

    print("== 360, what changes (control, run, run less control; se from five blocks of two years)")

    def line(n, v, f):
        x, y = f(c.ann[v]), f(r.ann[v])
        se = np.hypot(blocks([f(k) for k in c.y[v]]), blocks([f(k) for k in r.y[v]]))
        print(f"  {n:<44}{x:9.3f} {y:9.3f} {y - x:+9.3f}  se {se:.3f}  {'significant' if significant(y - x, se) else 'not significant'}")
        return y - x, se
    d, se = line("contrast, item 7's rows [K]", "ts", contrast)
    dtg, _ = line("mean T_s [K]", "ts", r.gm)
    line("longwave out, poles less equator [W m-2]", "olr", r.pe)
    line("absorbed sunlight, globe", "asr", r.gm)
    line("absorbed sunlight, poles less equator", "asr", r.pe)
    line("cloud cover, globe", "clt", r.gm)
    line("low cloud cover, globe", "cll", r.gm)
    for v, n in (("ts", "T_s [K]"), ("asr", "absorbed sunlight"), ("olr", "longwave out"), ("clt", "cloud cover"), ("cll", "low cloud"),
                 ("clm", "middle cloud"), ("clh", "high cloud"), ("pw", "vapour [kg m-2]"), ("sic", "ice cover")):
        print(f" {n}")
        table(names, c.bands(c.ann[v]), r.bands(r.ann[v]), "{:9.3f}" if v[:2] == "cl" or v == "sic" else "{:9.2f}")
    print(" cloud cover by level: sigma, then equator and poles (control, run)")
    for k, s in enumerate(r.sig):
        if s > 0.1:
            print(f"  {s:6.3f}" + "".join(f"   {tb.band(x.cl[k], x.lat, x.w, *b):6.3f}" for b in (EQ, POLE) for x in (c, r)))

    print("== account poles less equator [W m-2], + favours warm poles (control, run, change), then the change at the equator and at the poles")
    tc, tr = c.terms(), r.terms()
    for k in tc:
        q = tr[k] - tc[k]
        print(f"  {k:<22}{c.pe(tc[k]):+8.2f} {r.pe(tr[k]):+8.2f} {r.pe(q):+8.2f}   {tb.band(q, r.lat, r.w, *EQ):+8.2f} {tb.band(q, r.lat, r.w, *POLE):+8.2f}")
    print(f"  sums {sum(c.pe(v) for v in tc.values()):+.3f} {sum(r.pe(v) for v in tr.values()):+.3f}; closure {c.closure:+.3f} {r.closure:+.3f}")

    ice = r.y["sic"].max()  # any row in any year
    print(f"\n361: change of the contrast {d:+.2f} K, se {se:.2f}, largest yearly ice cover of a row {ice:.3f}, beyond 6 K: {'yes' if abs(d) > 6 else 'no'}")
    print("WORD:", word(d, se, dtg, ice, a.settled == "yes"))

    if a.first:
        f = Piece(a.first)
        print("\n== 362, year 1 of the run less the control's ten years: globe, equator, poles")
        net = lambda y: y["asr"] - y["olr"]  # noqa: E731
        s = np.std([c.pe(x) for x in net(c.y)], ddof=1)
        u = max(PUSH, FACTOR * 1.1 ** 0.5 * s)
        rows = {"net [W m-2]": net, "  sunlight, clear sky": lambda y: y["asr_cs"], "  longwave, clear sky": lambda y: -y["olr_cs"],
                "  clouds, sunlight": lambda y: y["asr"] - y["asr_cs"], "  clouds, longwave": lambda y: y["olr_cs"] - y["olr"],
                "low cloud": lambda y: y["cll"], "middle cloud": lambda y: y["clm"],
                "high cloud": lambda y: y["clh"], "cloud cover": lambda y: y["clt"], "T_s [K]": lambda y: y["ts"]}
        for k, g in rows.items():
            q = g(f.y)[0] - g(c.y).mean(0)
            v = r.gm(q), tb.band(q, r.lat, r.w, *EQ), tb.band(q, r.lat, r.w, *POLE)
            print(f"  {k:<24}" + " ".join(f"{x:+8.3f}" for x in v))
            if k.startswith("net"):
                dg, de, dp = v
        print(f"  poles less equator {dp - de:+.2f}, u {u:.2f} (year to year {s:.2f})")
        ok = a.settled == "yes" and significant(d, se)
        ice1 = f.y["sic"][0].max()
        print(f"  largest ice cover of a row in year 1: {ice1:.3f}")
        print("WORD:", "cannot be told, ice" if max(ice, ice1) > ICE else place(dp, de, dg, u, d) if ok else "none, the contrast has not changed significantly or the run is not settled")
        print("  by year, contrast: " + " ".join(f"{x:.2f}" for x in contrast(f.y["ts"])) + " | last piece " + " ".join(f"{x:.2f}" for x in contrast(r.y["ts"])))
    if a.fig:
        figure(c, r, a.fig)


def figure(c, r, png):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False, "font.size": 9, "axes.titlelocation": "left"})
    f, ax = plt.subplots(2, 2, figsize=(11, 8), constrained_layout=True)
    for x, col, n in ((c, "#666666", "present low cloud"), (r, "#257de0", 'low_cloud = "rh"')):
        ax[0, 0].plot(x.lat, x.ann["ts"], color=col, lw=2, label=n)
        ax[0, 1].plot(x.lat, x.ann["cll"], color=col, lw=2, label=n + ", low")
        ax[0, 1].plot(x.lat, x.ann["clt"], color=col, lw=2, ls=":", label=n + ", all")
        ax[1, 0].plot(x.lat, x.ann["asr"], color=col, lw=2, label=n + ", sunlight absorbed")
        ax[1, 0].plot(x.lat, x.ann["olr"], color=col, lw=2, ls=":", label=n + ", longwave out")
    ax[0, 0].set(title="a  Ground temperature", ylabel="K")
    ax[0, 1].set(title="b  Cloud cover", ylabel="fraction", ylim=(0, 1))
    ax[1, 0].set(title="c  Heat at the top", ylabel="W m⁻²")
    for p in ax.flat[:3]:
        p.set(xlabel="latitude [°]", xticks=range(-90, 91, 30))
        p.legend(frameon=False)
    p = ax[1, 1]
    m = p.pcolormesh(r.lat, r.sig, r.cl - c.cl, cmap="RdBu_r", vmin=-0.5, vmax=0.5, shading="nearest")
    p.set(title="d  Cloud by height, run less control", ylabel="σ", ylim=(1, 0.05), xlabel="latitude [°]", xticks=range(-90, 91, 30))
    f.colorbar(m, ax=p)
    f.savefig(png, dpi=95)


if __name__ == "__main__":
    main()
