"""Hadley test of question 306 (docs/plans/showers-hadley.md): does the tropical overturning of the
aquaplanet with a prescribed sea collapse with design A's existing parts, with and without the mixing?

    python tools/showers_hadley.py RUNDIR [--fig PNG] [--json FILE]     # RUNDIR/{control,today,mix,nomix}
    python tools/showers_hadley.py --point RUN [...]                    # the definition alone, any run
    python tools/showers_hadley.py --self-test

H, the number judged: the largest |psi| within 35 deg at the half level nearest sigma 0.7, mean of the two
hemispheres (`scorecard.hadley`, the definition of 22 November), from the time means of years 2 to 4.
Its uncertainty: psi at the two places of the maximum, from daily v and p_s, in blocks of 30 days; the
standard error of the mean of the blocks, widened by their lag-1 correlation (never narrowed), times
Student's t for 95 %. Loss = 1 - H(run) / H(today); its half width from both runs, taken as independent.
"""

import argparse
import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from scorecard import hadley, streamfunction  # noqa: E402

LIMIT = 0.26
SPINUP, END, BLOCK = 365, 1460, 30  # days
OLD_CONTROL, REPEAT = 15.6, 0.10
RUNS = ("control", "today", "mix", "nomix")
LEVELS = (0.3, 0.9)
SIGN = {"NH": 1.0, "SH": -1.0}  # upper branch poleward


def grid(run):
    meta = json.loads((run / "meta.json").read_text())
    return {
        "lat": np.asarray(meta["grid"]["lat"]), "nlon": len(meta["grid"]["lon"]),
        "sh": np.asarray(meta["config"]["sigma_half"]), "dt": float(meta["config"]["dt"]),
        "a": meta["planet"]["radius"], "g": meta["planet"]["gravity"],
    }


def psi_of(g, v, ps):
    return streamfunction(v, g["sh"], g["lat"], ps, g["a"], g["g"])


def strength(psi, g):
    """The definition of 22 November, whether both cells turn the right way, and the largest value of
    the right sign at any half level between LEVELS."""
    latd = np.degrees(g["lat"])
    h = hadley(psi, g["sh"], latd)
    k = int(np.argmin(np.abs(g["sh"] - 0.7)))
    rows = (g["sh"] >= LEVELS[0]) & (g["sh"] <= LEVELS[1])
    out = {"places": {}, "signs": {}, "right_way": True}
    any_level, out["any_places"] = [], {}
    for name, side in (("NH", latd > 0), ("SH", latd < 0)):
        j = int(np.argmin(np.abs(latd - h[name]["lat_of_max"])))
        out["places"][name] = j
        out["signs"][name] = float(np.sign(psi[k, j]))
        out["right_way"] &= bool(psi[k, j] * SIGN[name] > 0)
        x = np.where(rows[:, None] & side & (np.abs(latd) < 35), SIGN[name] * psi, -np.inf)
        kk, jj = np.unravel_index(int(x.argmax()), x.shape)
        any_level.append(x[kk, jj] / 1e10)
        out["any_places"][name] = (int(kk), int(jj))
        out[name] = {"H": h[name]["max_psi_1e10_kg_s"], "lat": h[name]["lat_of_max"], "edge": h[name]["edge_lat"]}
    out["H"] = 0.5 * (out["NH"]["H"] + out["SH"]["H"])
    out["H_any_level"] = float(np.mean(any_level))
    out["k"] = k
    return out


def daily(run, g):
    """Days and daily zonal-mean v [day, lev, lat] and p_s [day, lat]."""
    files = sorted((run / "fields").glob("v_*.npy"))
    days, v, ps = [], [], []
    for f in files:
        step = int(f.stem.split("_")[1])
        days.append(step * g["dt"] / 86400.0)
        v.append(np.load(f).reshape(len(g["sh"]) - 1, len(g["lat"]), g["nlon"]).mean(axis=2))
        ps.append(np.load(f.with_name(f"ps_{f.stem.split('_')[1]}.npy")).reshape(len(g["lat"]), g["nlon"]).mean(axis=1))
    return np.asarray(days), np.asarray(v, float), np.asarray(ps, float)


def t95(df):
    """Student's t, two-sided 95 %: Cornish-Fisher series, within 0.3 % from 4 degrees of freedom on; below
    that between the tabulated values (1, 2, 3, 4), linear in ln t and 1/df."""
    if df < 4:
        return float(np.exp(np.interp(1 / max(df, 1.0), [1 / 4, 1 / 3, 1 / 2, 1], np.log([2.776, 3.182, 4.303, 12.706]))))
    z, n = 1.959964, df
    return (z + (z**3 + z) / (4 * n) + (5 * z**5 + 16 * z**3 + 3 * z) / (96 * n**2)
            + (3 * z**7 + 19 * z**5 + 17 * z**3 - 15 * z) / (384 * n**3))


def half_width(blocks):
    """95 % half width of the mean of a block series; the lag-1 correlation can only widen it. The
    correlation of a short series comes out low by about (1 + 3 r) / n (Kendall 1954), put back here.
    Above 0.7 the series is too short to say anything: infinite, so the answer is "undecided"."""
    x = np.asarray(blocks, float)
    d, m = x - x.mean(), len(x)
    r = float((d[1:] * d[:-1]).sum() / (d * d).sum()) if d.any() else 0.0
    r = max((m * r + 1) / (m - 3), 0.0)
    if r > 0.7:
        return float("inf"), r
    n = m * (1 - r) / (1 + r)
    return t95(n - 1) * x.std(ddof=1) / np.sqrt(n), r


def in_blocks(series):
    n = len(series) // BLOCK
    return series[: n * BLOCK].reshape(n, BLOCK).mean(axis=1)


def read(run):
    g = grid(run)
    clim = run / "climatology"
    s = strength(psi_of(g, np.load(clim / "zonal_v.npy"), np.load(clim / "zonal_ps.npy")), g)
    days, v, ps = daily(run, g)
    use = (days > SPINUP) & (days <= END)
    if use.sum() != END - SPINUP:
        sys.exit(f"{run}: {use.sum()} days between day {SPINUP} and {END}, {END - SPINUP} wanted")
    v, ps, days = v[use], ps[use], days[use]
    psi = np.array([psi_of(g, a, b) for a, b in zip(v, ps)])
    series = 0.5 * sum(s["signs"][n] * psi[:, s["k"], j] for n, j in s["places"].items()) / 1e10
    blocks = in_blocks(series)
    s["u"], s["r1"] = half_width(blocks)
    s["u_any_level"], _ = half_width(in_blocks(
        0.5 * sum(SIGN[n] * psi[:, k, j] for n, (k, j) in s["any_places"].items()) / 1e10))
    s["blocks"] = blocks.tolist()
    s["H_daily"] = strength(psi_of(g, v.mean(axis=0), ps.mean(axis=0)), g)["H"]
    s["years"] = [strength(psi_of(g, v[y * 365:(y + 1) * 365].mean(axis=0),
                                  ps[y * 365:(y + 1) * 365].mean(axis=0)), g)["H"] for y in range(3)]
    s.update(rain(run, g))
    s["heat"] = heating(run, g)
    return s


def zonal(run, g, name):
    return np.load(run / "climatology" / f"mean_{name}.npy").reshape(len(g["lat"]), g["nlon"]).mean(axis=1)


def rain(run, g):
    latd = np.degrees(g["lat"])
    w = np.cos(g["lat"]) * (np.abs(latd) < 15)
    out = {"latd": latd.tolist()}
    for name in ("precip", "precip_conv", "precip_ls"):
        out[name] = (zonal(run, g, name) * 86400.0).tolist()
    p = np.asarray(out["precip"])
    out["rain_equator"] = float(p[np.argsort(np.abs(latd))[:2]].mean())
    out["rain_max"], out["rain_max_lat"] = float(p.max()), float(abs(latd[p.argmax()]))
    for name in ("cape", "conv_active", "conv_skipped", "conv_shallow", "pw"):
        out[name] = float((zonal(run, g, name) * w).sum() / w.sum())
    out["conv_share"] = float((np.asarray(out["precip_conv"]) * w).sum() / (p * w).sum())
    return out


def heating(run, g):
    """Heating by process and level, mean over 15 S to 15 N, K/day; and the largest error of closure."""
    info = json.loads((run / "climatology" / "heat_budget.json").read_text())
    x = np.load(run / "climatology" / "heat_terms.npy")
    st = np.load(run / "climatology" / "heat_storage.npy")
    latd = np.degrees(g["lat"])
    w = np.cos(g["lat"]) * (np.abs(latd) < 15)
    names = info["terms"]
    x = x.reshape(len(names), len(g["sh"]) - 1, len(g["lat"]), g["nlon"])
    st = st.reshape(x.shape[1:])
    m = (x.mean(axis=3) * w).sum(axis=2) / w.sum() * 86400.0
    return {"sigma": (0.5 * (g["sh"][1:] + g["sh"][:-1])).tolist(),
            "terms": {n: m[i].tolist() for i, n in enumerate(names)},
            "closure_K_day": float(np.abs(st - x.sum(axis=0)).max() * 86400.0)}


def loss(run, base, key="H"):
    """Share lost against the base run and its 95 % half width."""
    u = "u" + key[1:]
    q = run[key] / base[key]
    return 1.0 - q, q * np.hypot(run[u] / run[key], base[u] / base[key])


def side(l, u):
    return "more" if l - u > LIMIT else "less" if l + u < LIMIT else "undecided"


def pattern(mix, nomix):
    """The coordinator's rule from the two answers."""
    if "undecided" in (mix, nomix):
        return "undecided: report, do not choose"
    return {("more", "less"): "A goes on without A5; thin air stays an open fault",
            ("more", "more"): "both lose more: stop and report",
            ("less", "less"): "A goes on whole",
            ("less", "more"): "another pattern: report, do not choose"}[(mix, nomix)]


def verdict(r):
    """Judged against today's run. The same rule read against the control and with the largest value at any
    level must give the same answer, and the control must repeat. The definition of 22 November takes |psi|
    and so can pick a cell that turns the wrong way (it did for "shallower"); the any-level reading cannot."""
    out = {}
    for label, base, key in (("judged", "today", "H"), ("against the control", "control", "H"),
                             ("any level", "today", "H_any_level")):
        ls = {n: loss(r[n], r[base], key) for n in ("mix", "nomix")}
        out[label] = {n: (*ls[n], side(*ls[n])) for n in ls}
        out[label]["pattern"] = pattern(out[label]["mix"][2], out[label]["nomix"][2])
    old = r["control"]["years"][0]
    stops = []
    if abs(old / OLD_CONTROL - 1) > REPEAT:
        stops.append(f"the control does not repeat: year 2 {old:.1f} against {OLD_CONTROL}")
    if len({out[k]["pattern"] for k in out}) > 1:
        stops.append("the three readings disagree")
    out["stops"] = stops
    out["verdict"] = out["judged"]["pattern"] if not stops else "report, do not choose: " + "; ".join(stops)
    return out


def table(r):
    for n in RUNS:
        if not r[n]["right_way"]:
            print(f"NOTE {n}: a place read turns the wrong way")
    print("| run | H ± u [1e10 kg/s] | NH at lat / SH at lat | any level | from daily | years 2, 3, 4 | r1 |")
    print("|---|---|---|---|---|---|---|")
    for n in RUNS:
        s = r[n]
        print(f"| {n} | {s['H']:.2f} ± {s['u']:.2f} | {s['NH']['H']:.1f} at {s['NH']['lat']:.0f} / "
              f"{s['SH']['H']:.1f} at {s['SH']['lat']:.0f} | {s['H_any_level']:.2f} | {s['H_daily']:.2f} | "
              f"{', '.join(f'{y:.1f}' for y in s['years'])} | {s['r1']:.2f} |")
    print("\n| run | rain equator, max at lat [mm/day] | 0-15 deg: deep / skipped / shallow | CAPE | conv. share | vapour [mm] | closure K/day |")
    print("|---|---|---|---|---|---|---|")
    for n in RUNS:
        s = r[n]
        print(f"| {n} | {s['rain_equator']:.1f}, {s['rain_max']:.1f} at {s['rain_max_lat']:.0f} | {s['conv_active']:.2f} / "
              f"{s['conv_skipped']:.2f} / {s['conv_shallow']:.2f} | {s['cape']:.0f} | {s['conv_share']:.2f} | "
              f"{s['pw']:.1f} | {s['heat']['closure_K_day']:.1e} |")


def figure(r, path):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    colour = dict(zip(RUNS, ("0.55", "k", "tab:red", "tab:blue")))
    fig, ax = plt.subplots(1, 3, figsize=(13, 4.2), constrained_layout=True)
    for n in RUNS:
        s = r[n]
        ax[0].plot(np.arange(len(s["blocks"])) * BLOCK + SPINUP + BLOCK / 2, s["blocks"], color=colour[n], label=n)
        ax[1].plot(s["latd"], s["precip_conv"], color=colour[n], label=n)
        ax[1].plot(s["latd"], s["precip_ls"], color=colour[n], ls=":")
        ax[2].plot(s["heat"]["terms"]["simplified_betts_miller"], s["heat"]["sigma"], color=colour[n], label=n)
    ax[0].set(xlabel="day", ylabel="overturning, 30-day means [1e10 kg/s]", ylim=(0, None))
    ax[1].set(xlabel="latitude", ylabel="rain [mm/day]: line convective, dots large-scale", xlim=(-60, 60))
    ax[2].set(xlabel="convective heating, 15S-15N [K/day]", ylabel="sigma", ylim=(1, 0))
    ax[0].legend()
    fig.savefig(path, dpi=100)


def self_test():
    # a cell pair with a known psi: v = A cos-shaped in the vertical, psi = analytic
    lat = np.radians(np.linspace(-87.5, 87.5, 36))
    sh = np.linspace(0, 1, 51)
    g = {"lat": lat, "nlon": 1, "sh": sh, "a": 6.4e6, "g": 9.8}
    mid = 0.5 * (sh[1:] + sh[:-1])
    prof = np.where(mid < 0.7, 1 / 0.7, -1 / 0.3)
    f = np.sin(np.radians(180 * np.clip(np.degrees(lat) / 30, -1, 1)))
    s = strength(psi_of(g, prof[:, None] * f[None, :], np.full(36, 1e5)), g)
    j = s["places"]["NH"]
    want = 2 * np.pi * 6.4e6 * np.cos(lat[j]) / 9.8 * 1e5 * f[j] / 1e10
    assert np.isclose(s["H"], want) and np.isclose(s["H_any_level"], want) and s["right_way"], (s, want)
    assert not strength(psi_of(g, -prof[:, None] * f[None, :], np.full(36, 1e5)), g)["right_way"]
    assert abs(t95(35) - 2.0301) < 2e-3 and abs(t95(4) - 2.7764) < 8e-3, (t95(35), t95(4))
    assert abs(t95(1) - 12.706) < 1e-3 and abs(t95(2) - 4.303) < 1e-3
    rng = np.random.default_rng(1)
    for rho in (0.0, 0.5, 0.8, 0.9):
        hit = 0
        for _ in range(2000):
            e = rng.normal(size=136)
            for i in range(1, 136):
                e[i] += rho * e[i - 1]
            x = 10 + e[-36:]
            hit += abs(x.mean() - 10) < half_width(x)[0]
        print(f"block correlation {rho}: the half width covers the truth in {hit / 20:.1f} %")
        assert hit / 2000 > 0.90, rho
    b = {"H": 10.0, "u": 0.3, "H_any_level": 11.0, "u_any_level": 0.3}
    assert side(*loss({"H": 5.0, "u": 0.3}, b)) == "more"
    assert side(*loss({"H": 9.0, "u": 0.3}, b)) == "less"
    assert side(*loss({"H": 7.4, "u": 0.3}, b)) == "undecided"

    def runs(mix, nomix, control=15.6, any_mix=None):
        z = lambda h, a=None: {"H": h, "u": 0.3, "H_any_level": a or h, "u_any_level": 0.3, "years": [h] * 3, "right_way": True}  # noqa: E731
        return {"control": z(control), "today": z(15.0), "mix": z(mix, any_mix), "nomix": z(nomix)}

    assert "without A5" in verdict(runs(5, 15))["verdict"]
    assert "stop" in verdict(runs(5, 6))["verdict"]
    assert "whole" in verdict(runs(14, 14))["verdict"]
    assert "another" in verdict(runs(14, 5))["verdict"]
    assert "undecided" in verdict(runs(11.1, 14, control=15.0))["verdict"]
    assert "disagree" in verdict(runs(5, 15, any_mix=14))["verdict"]
    assert "repeat" in verdict(runs(5, 15, control=12))["verdict"]
    print("self-test passed")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("rundir", nargs="?")
    ap.add_argument("--point", nargs="+")
    ap.add_argument("--fig")
    ap.add_argument("--json")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    if a.point:
        for d in map(pathlib.Path, a.point):
            g = grid(d)
            s = strength(psi_of(g, np.load(d / "climatology/zonal_v.npy"), np.load(d / "climatology/zonal_ps.npy")), g)
            print(f"{d.name}: H {s['H']:.2f}, any level {s['H_any_level']:.2f}, right way {s['right_way']}, "
                  f"at {s['NH']['lat']:.0f} and {s['SH']['lat']:.0f}")
        return None
    if not a.rundir:
        ap.error("RUNDIR wanted")
    r = {n: read(pathlib.Path(a.rundir) / n) for n in RUNS}
    v = verdict(r)
    table(r)
    print()
    for k in ("judged", "against the control", "any level"):
        print(f"{k}: " + "; ".join(f"{n} loses {100 * v[k][n][0]:.0f} ± {100 * v[k][n][1]:.0f} % ({v[k][n][2]})"
                                   for n in ("mix", "nomix")) + f" -> {v[k]['pattern']}")
    print("VERDICT:", v["verdict"])
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps({"runs": r, "verdict": v}, indent=1))
    if a.fig:
        figure(r, a.fig)
    return None


if __name__ == "__main__":
    main()
