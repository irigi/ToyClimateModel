#!/usr/bin/env python3
"""Where do the 19 K of the red star's planet sit? Budget rows of our item 5 pair, our Hab 1 run and the four THAI Hab 1 models.
Predictions first, in docs/plans/red-star-warmth.md. Information; saved files only; reads no wind.

  python tools/red_star_warmth.py FIGURE.png [ITEM5_FOLDER HAB1_RUN MODELS_FOLDER]

The models' global means are checked against Sergeev et al. (2022), Table 4 (p. 9 of arXiv:2109.11459).
"""
import json
import pathlib
import sys

import matplotlib
import netCDF4
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from planet_items import DAY, Run  # noqa: E402
from thai_hab1 import Grid  # noqa: E402
from thai_hab1_reference import field, side_means  # noqa: E402

HALVES = {}  # clear-sky greenhouse share of the day and the night half, Hab 1
SB = 5.670374419e-8
G_TR1E, CP_N2 = 9.12, 1039.0  # Fauchez et al. (2020): gravity of TRAPPIST-1e; dry N2, for the heating integrals only
TABLE4 = {"ExoCAM": (-37.9, 15.5), "LMDG": (-21.8, 5.1), "ROCKE3D": (-44.6, 9.3), "UM": (-48.1, 10.1)}


def rows(inc, asr, asrc, olr, olrc, emit, air, down, pw, cover, ts):
    """Area means in W/m2 -> the table's rows."""
    return {
        "T_s [K]": ts, "light arriving": inc, "taken up, planet": asr, "albedo": 1 - asr / inc, "albedo, clear sky": 1 - asrc / inc,
        "air, share of light": air / inc, "ground, share of light": (asr - air) / inc, "reaching the ground, share": down / inc,
        "cloud effect, light": asr - asrc, "  as share of light": (asr - asrc) / inc, "cloud effect, heat": olrc - olr, "clouds, net": asr - asrc + olrc - olr,
        "greenhouse, clear, share": 1 - olrc / emit, "greenhouse, all, share": 1 - olr / emit, "heat lost": olr, "net at the top": asr - olr,
        "column water [kg/m2]": pw, "cloud cover": cover, "_emit": emit, "_asrc": asrc, "_olrc": olrc,
    }


def pair(path, years):
    r = Run(path)
    n = len(r.years)
    a, b = years[0] - 1, years[1]

    def m(c):
        return float(np.mean([r.grid.mean(r.map(y, c)) for y in r.years[a:b]]))

    k = np.clip(((r.diag["time_s"] / DAY - 1e-6) // r.block).astype(int), 0, n - 1)
    use = (k >= a) & (k < b)
    day = {c: float(r.diag[c][use].mean()) for c in ("rsds", "sfc_net", "rlds", "rlus", "shf", "lhf")}
    ground = day["sfc_net"] - day["rlds"] + day["rlus"] + day["shf"] + day["lhf"]
    emit = float(np.mean([r.grid.mean(SB * r.map(y, "ts") ** 4) for y in r.years[a:b]]))
    return rows(m("rsdt"), m("asr"), m("asr_cs"), m("olr"), m("olr_cs"), emit, m("asr") - ground, day["rsds"], m("pw"), m("clt"), m("ts"))


def hab1(path):
    run = pathlib.Path(path)
    meta = json.loads((run / "meta.json").read_text())
    g = Grid(meta)

    def f(c):
        x = np.load(run / "climatology" / f"mean_{c}.npy")
        x = x.reshape(len(meta["grid"]["lat"]), -1)
        if not np.isfinite(x).all():
            raise SystemExit(f"{c}: not finite")
        return x

    def m(c):
        return g.mean(f(c))

    ground = m("sfc_net") - m("rlds") + m("rlus") + m("shf") + m("lhf")
    HALVES["ours"] = [1 - g.mean(f("olr_cs"), h) / g.mean(SB * f("ts") ** 4, h) for h in ("day", "night")]
    return rows(m("rsdt"), m("asr"), m("asr_cs"), m("olr"), m("olr_cs"), g.mean(SB * f("ts") ** 4), m("asr") - ground, m("rsds"), m("pw"), m("clt"), m("ts"))


def model(folder, name):
    d = netCDF4.Dataset(folder / f"Hab1_time_mean_{name}.nc")
    lat, lon = field(d, "latitude"), field(d, "longitude")

    def m(x):
        return side_means(x, lat, lon)[0]

    def v(n):
        return field(d, n)

    def column(rate, p):
        """Heating rate [K/s] on mid levels at pressure p [Pa] -> W/m2; layer edges halfway, 0 and p's own end mirrored."""
        k = np.argsort(p.mean(axis=(1, 2)))
        rate, p = rate[k], p[k]
        half = 0.5 * (p[1:] + p[:-1])
        ground = p[-1:] + (p[-1:] - half[-1:])
        edge = np.concatenate([np.zeros_like(p[:1]), half, ground])
        return (rate * np.diff(edge, axis=0)).sum(axis=0) * CP_N2 / G_TR1E

    if name == "ExoCAM":
        inc, asr, asrc, olr, olrc, ts = (v(n) for n in ("FDSTOA", "FSNT", "FSNTC", "FLNT", "FLNTC", "TS"))
        heat, p, down, pw, cover = v("QRS") / 86400.0, v("air_pressure"), v("FSDS"), v("TMQ"), v("CLDTOT")
    elif name == "LMDG":
        inc, asr, asrc, olr, olrc, ts = (v(n) for n in ("ISR", "ASR", "ASRcs", "OLR", "OLRcs", "tsurf"))
        heat, p, down, pw, cover = v("zdtsw"), v("p"), v("fluxsurfsw"), v("h2o_vap_col"), v("CLFt")
    elif name == "ROCKE3D":
        inc, asr, olrc, ts = v("incsw_toa"), v("srnf_toa"), v("olrcs"), v("tgrnd") + 273.15
        asrc, olr = inc - v("swup_toa_clrsky"), olrc - v("lwcrf_toa")
        heat, p, down, cover = v("swhr"), v("p_3d"), v("swds"), v("totcld") / 100.0
        pw = None
    else:
        inc, ts = v("STASH_m01s01i207"), v("STASH_m01s00i024")
        asr, asrc = inc - v("STASH_m01s01i205"), inc - v("STASH_m01s01i209")
        olr, olrc = v("STASH_m01s02i205"), v("STASH_m01s02i206")
        heat, p, down, pw, cover = v("STASH_m01s01i232"), v("STASH_m01s00i408"), v("STASH_m01s01i235"), v("STASH_m01s30i461"), v("STASH_m01s09i217")
    if np.nanmax(p) < 5000:
        p = p * 100.0
    if pw is None:
        pw = column(v("q"), p) / CP_N2  # sum of q dp / g
    air = column(heat, p)
    HALVES[name] = [1 - c / e for c, e in zip(side_means(olrc, lat, lon)[1:], side_means(SB * ts**4, lat, lon)[1:])]
    out = rows(*(m(x) for x in (inc, asr, asrc, olr, olrc, SB * ts**4, air, down, pw, cover, ts)))
    for got, printed in zip((out["cloud effect, light"], out["cloud effect, heat"]), TABLE4[name]):
        if abs(got - printed) > 0.6:
            print(f"  NOTE {name}: cloud effect {got:+.1f}, printed {printed:+.1f}")
    if name == "LMDG":  # the one model that also gives the ground's own albedo: a check of the heating integral
        print(f"  check LMDG: air by the heating {m(air):.1f}, by planet less ground {m(asr - down * (1 - v('ALB'))):.1f} W/m2")
    return out


def split(a, b):
    """Emission temperature of the ground, a less b, in kelvin; exact by logarithmic means."""
    def lm(x, y):
        return (x - y) / np.log(x / y) if abs(x - y) > 1e-9 else x

    ta, tb = (a["_emit"] / SB) ** 0.25, (b["_emit"] / SB) ** 0.25
    t = lm(ta, tb) / 4
    olr = lm(a["heat lost"], b["heat lost"])
    leak = lm(1 - a["greenhouse, all, share"], 1 - b["greenhouse, all, share"])
    d = {k: a[k] - b[k] for k in a}
    ghc = a["cloud effect, heat"] / a["_emit"] - b["cloud effect, heat"] / b["_emit"]
    parts = [t * d["light arriving"] / olr * (b["_asrc"] / b["light arriving"]),
             t * (d["_asrc"] - d["light arriving"] * (b["_asrc"] / b["light arriving"])) / olr,
             t * d["cloud effect, light"] / olr, -t * d["net at the top"] / olr, t * d["greenhouse, clear, share"] / leak, t * ghc / leak]
    assert abs(sum(parts) - (ta - tb)) < 1e-6, (sum(parts), ta - tb)
    return ta - tb, parts


def show(columns):
    names = list(columns)
    print(f"{'':28}" + "".join(f"{n:>11}" for n in names))
    for k in next(iter(columns.values())):
        if not k.startswith("_"):
            print(f"{k:28}" + "".join(f"{columns[n][k]:11.3f}" if abs(columns[n][k]) < 1.5 else f"{columns[n][k]:11.1f}" for n in names))


def figure(ours, models):
    ink, soft, grid, blue = "#191919", "#666666", "#e7e7e7", "#257de0"
    plt.rcParams.update({"font.size": 9, "text.color": ink, "xtick.color": soft, "ytick.color": ink, "axes.edgecolor": soft})
    fig, ax = plt.subplots(1, 2, figsize=(11, 4.2), constrained_layout=True, width_ratios=(1.15, 1))
    r = [("light taken up by the air", lambda x, n: x["air, share of light"]), ("light taken up by the ground", lambda x, n: x["ground, share of light"]),
         ("light sent back by clouds", lambda x, n: -x["  as share of light"]), ("light sent back, clear sky", lambda x, n: x["albedo, clear sky"]),
         ("clear-sky greenhouse, planet", lambda x, n: x["greenhouse, clear, share"]), ("     day half", lambda x, n: HALVES[n][0]), ("     night half", lambda x, n: HALVES[n][1])]
    for i, (_, f) in enumerate(r):
        v = [f(m, n) for n, m in models.items()]
        ax[0].plot([min(v), max(v)], [i, i], color=grid, lw=6, solid_capstyle="round", zorder=1)
        ax[0].plot(v, [i] * 4, "o", color=soft, ms=6, mec="white", zorder=2, label="four published models" if i == 0 else None)
        ax[0].plot(f(ours, "ours"), i, "D", color=blue, ms=8, mec="white", zorder=3, label="ours" if i == 0 else None)
    ax[0].set_yticks(range(len(r)), [x[0] for x in r])
    ax[0].invert_yaxis()
    ax[0].axvline(0, color=soft, lw=0.8)
    ax[0].legend(frameon=False, loc="upper left")
    ax[0].set_title("Hab 1: share of the light, or of the ground's heat")
    parts = ("clear-sky light", "clouds, light", "not in balance", "clear greenhouse", "clouds, heat")
    for j, (n, m) in enumerate(models.items()):
        _, p = split(ours, m)
        ax[1].plot(p[1:], np.arange(5) + (j - 1.5) * 0.14, "o^sv"[j], color=soft, ms=6, mec="white", label=n)
    ax[1].set_yticks(range(5), parts)
    ax[1].invert_yaxis()
    ax[1].axvline(0, color=soft, lw=0.8)
    ax[1].legend(frameon=False, loc="center left", bbox_to_anchor=(1, 0.5), title="ours less")
    ax[1].set_title("Hab 1: where our extra warmth sits [K]")
    for x in ax:
        x.spines[["top", "right"]].set_visible(False)
        x.grid(axis="x", color=grid, lw=0.6)
        x.set_axisbelow(True)
    fig.savefig(sys.argv[1], dpi=110)


def main():
    a = sys.argv[2:] or ["out/info46", "out/hab1/info", "reference/thai_hab1"]
    five = {"red 16-25": pair(pathlib.Path(a[0]) / "i5_adleo", (16, 25)), "red yr 1": pair(pathlib.Path(a[0]) / "i5_adleo", (1, 1)),
            "Sun yr 1": pair(pathlib.Path(a[0]) / "i5_sun", (1, 1)), "Sun yr 2": pair(pathlib.Path(a[0]) / "i5_sun", (2, 2))}
    print("Item 5, ours, W/m2 unless said")
    show(five)
    print("\nHab 1, ours and the four models")
    models = {n: model(pathlib.Path(a[2]), n) for n in TABLE4}
    ours = hab1(a[1])
    show({"ours": ours, **models})
    print("\nOurs against the four: below all, inside, above all")
    for k in ours:
        if not k.startswith("_"):
            v = [m[k] for m in models.values()]
            print(f"  {k:28} {'BELOW' if ours[k] < min(v) else 'ABOVE' if ours[k] > max(v) else 'inside'}")
    print("\nGround's emission temperature, ours less the model [K], and where it sits")
    print(f"{'':10}{'total':>8}" + "".join(f"{x:>17}" for x in ("light arriving", "clear-sky light", "clouds, light", "not in balance", "clear greenhouse", "clouds, heat")))
    for n, m in models.items():
        t, p = split(ours, m)
        print(f"{n:10}{t:8.1f}" + "".join(f"{x:17.1f}" for x in p))
    print("\nClear-sky greenhouse share, day half and night half: " + "; ".join(f"{n} {d:.3f} {x:+.3f}" for n, (d, x) in HALVES.items()))
    figure(ours, models)


if __name__ == "__main__":
    main()
