#!/usr/bin/env python3
"""The model's vegetation rule on a saved, fixed climate (docs/plans/vegetation-fixed-climate.md, whose limits were
committed before this tool): no feedback of the plants on the climate, no model run.

    python -I tools/veg_fixed_climate.py --self-test
    python -I tools/veg_fixed_climate.py test       # must repeat the saved maps; exit 1 if not
    python -I tools/veg_fixed_climate.py v1|v2|v3   # each runs `test` first and stops if it fails
    python -I tools/veg_fixed_climate.py figure

Run folders are only read. Output: out/veg_fixed_climate/*.json. Data and runs: TOYCLIM_PROJECTS (parent of the worktrees).
Rule: crates/toyclim-core/src/surface/vegetation/mod.rs (Brovkin et al. 1997 eq. (2); Bathiany et al. 2012 eq. (1);
gdd_a11 as fitted). Classes and score: tools/veg_compare.py. Boxes: tools/water_budget.py.
"""
import argparse
import glob
import itertools
import json
import os
import pathlib
import sys

os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from veg_compare import classify, gaussian_weights, score  # noqa: E402
from water_budget import BOXES  # noqa: E402

B = pathlib.Path(os.environ.get("TOYCLIM_PROJECTS", "/home/blue-whale/Projects"))
PV = B / "tcm-wt-veg/out/pv"
REF = B / "tcm-wt-veg/reference/derived"
SMOOTH = B / "tcm-wt-veg/out/smooth-t42"
LADDER = B / "tcm-wt-maps/out/ladder"
OUT = ROOT / "out/veg_fixed_climate"
DAYS, YEAR, T0 = 365.25, 365.25 * 86400.0, 273.15
SNOW_LINE = 1.0  # kg m-2 in the least month: "never free of snow" (choice of the plan)
CONTROL = [LADDER / "sea/years", LADDER / "sea/year9"]
JUMPS = {4: 0.0494, 5: 0.0522, 6: 0.0559}  # land mean of the change, coupled run (entry of 2026-12-22)


# ---- the rule --------------------------------------------------------------------------------------------------------
def v_star(gdd, p):
    e = np.exp(1.7e-4 * (gdd - 900.0))
    p1 = 28.0 * np.sqrt(e)
    p2 = p1 + e / np.sqrt(0.03 * 0.0011)
    d = np.maximum(1.03 / (1.0 + 0.0011 * ((p - p1) / e) ** 2) - 0.03, 0.0)
    return 1.0 - np.where(p < p1, 1.0, np.where(p > p2, 0.0, d))


def tree_1997(t_c, p):
    x = np.maximum(t_c + 15.0, 0.0)
    pa = np.maximum(p, 0.0) ** 3.0
    return np.where((x > 0) & (p > 0), 0.95 * -np.expm1(-0.45 * x) * pa / (pa + 2.6e6 * np.exp(0.155 * x)), 0.0)


def tree_gdd(gdd, p):
    x = np.maximum(gdd - 800.0, 0.0)
    pa = np.maximum(p, 0.0) ** 3.147661493771708
    den = pa + 34.18444511117607 * x * x * np.exp(3.726830288086632e-05 * x)
    f = 0.95 * -np.expm1(-0.9999999999717322 * x) * pa / np.where(den > 0, den, 1.0)
    return np.where((x > 0) & (p > 0), f, 0.0)


def equilibrium(c, form="brovkin1997"):
    """(f*, v*) of a climate dict t [K], gdd [K d], p [mm/yr], free (share of the time without snow, or bool)."""
    v = v_star(c["gdd"], c["p"])
    f = tree_1997(c["t"] - T0, c["p"]) if form == "brovkin1997" else tree_gdd(c["gdd"], c["p"])
    bare = np.asarray(c["free"]) <= 0
    return np.where(bare, 0.0, np.minimum(f, v)), np.where(bare, 0.0, v)


# ---- climates --------------------------------------------------------------------------------------------------------
def from_months(tas, p_mm, snw, line=SNOW_LINE):
    """Climate from 12 monthly temperatures, the year's rain and 12 monthly snow masses (None: never permanent)."""
    free = np.ones_like(p_mm) if snw is None else (snw.min(axis=0) < line).astype(float)
    return {"t": tas.mean(axis=0), "gdd": DAYS * np.maximum(tas - T0, 0.0).mean(axis=0), "p": p_mm, "free": free}


def months(runs):
    """Monthly tas, year's rain [mm/yr], monthly snow: mean over runs, weighted by their numbers of samples."""
    acc, n = None, 0
    for r in runs:
        c = pathlib.Path(r) / "climatology"
        k = json.load(open(c / "sums.json"))["count"]
        a = [np.load(c / f"monthly_{f}.npy").astype(float) for f in ("tas", "precip", "snw")]
        acc = [k * x for x in a] if acc is None else [s + k * x for s, x in zip(acc, a)]
        n += k
    tas, pr, snw = (x / n for x in acc)
    return tas, pr.mean(axis=0) * YEAR, snw


def climate(runs, line=SNOW_LINE):
    return from_months(*months(runs), line)


def observed(tr):
    d = REF / f"t{tr}"
    return from_months(np.load(d / "tas.npy").astype(float), np.load(d / "pr.npy").astype(float).mean(axis=0) * DAYS, None)


def restart_climate(run, shape):
    a = np.load(pathlib.Path(run) / "restart/veg_last.npy").ravel()[: 4 * shape[0] * shape[1]].reshape(*shape, 4)
    return {"t": a[..., 0], "gdd": a[..., 1], "p": a[..., 2] * YEAR, "free": a[..., 3]}


def restart_map(run, shape):
    n = shape[0] * shape[1]
    return tuple(np.load(pathlib.Path(run) / f"restart/grid_veg_{x}.npy").ravel()[:n].reshape(shape)
                 for x in ("tree", "vegetated"))


def land_of(run):
    return np.load(sorted(glob.glob(str(pathlib.Path(run) / "fields/land_*.npy")))[-1]).astype(float)


def mean_climate(cs):
    return {k: np.mean([c[k] for c in cs], axis=0) for k in ("t", "gdd", "p", "free")}


def change_of(a, b, land, w):
    """Between two maps, over land: mean, 95th percentile and largest of max(|df|, |dv|); share that changes class [%]."""
    l = land > 0
    x, wl = np.maximum(abs(a[0] - b[0]), abs(a[1] - b[1]))[l], w[l]
    o = np.argsort(x)
    p95 = x[o][np.searchsorted(np.cumsum(wl[o]), 0.95 * wl.sum())]
    diff = classify(*a) != classify(*b)
    return {"mean": float((wl * x).sum() / wl.sum()), "p95": float(p95), "largest": float(x.max()),
            "class_all": float(100 * w[l & diff].sum() / wl.sum())}


# ---- reading ---------------------------------------------------------------------------------------------------------
class Grid:
    def __init__(self, tr, run):
        self.land = land_of(run)
        self.shape = self.land.shape
        self.w = gaussian_weights(*self.shape) * self.land
        ref = np.load(REF / f"t{tr}/potveg_class.npy").astype(int)
        self.ref = np.where(self.land > 0, ref, 0)
        x, _ = np.polynomial.legendre.leggauss(self.shape[0])
        self.lat = np.degrees(np.arcsin(x[::-1]))
        self.lon = 360.0 * np.arange(self.shape[1]) / self.shape[1]

    def box(self, s, n, w, e):
        la, lo = np.meshgrid(self.lat, (self.lon + 180) % 360 - 180, indexing="ij")
        return (la >= s) & (la <= n) & (lo >= w) & (lo <= e)

    def read(self, m):
        """Score, class shares, desert found and right [%] of a map m = (f, v)."""
        c = np.where(self.land > 0, classify(*m), 0)
        cmp = self.ref > 0
        w, tot = self.w, self.w[cmp].sum()
        agree, table, _ = score(c, self.ref, w)
        rd, md = cmp & (self.ref == 3), cmp & (c == 3)
        both = w[rd & md].sum()
        out = {"score": agree, "table": table.tolist(),
               "shares": [float(100 * w[cmp & (c == k)].sum() / tot) for k in (1, 2, 3)],
               "found": float(100 * both / w[rd].sum()), "right": float(100 * both / max(w[md].sum(), 1e-30)), "boxes": {}}
        for name, *b in BOXES:
            q = self.box(*b) & cmp
            out["boxes"][name] = [float(100 * w[q & (x == 3)].sum() / max(w[q].sum(), 1e-30)) for x in (c, self.ref)]
        return out

    def change(self, a, b):
        """Between two maps: land mean, 95th percentile and largest of max(|df|, |dv|); share of the land that changes class,
        of all land and of the compared land [%]."""
        out = change_of(a, b, self.land, self.w)
        cmp = self.ref > 0
        out["class_compared"] = float(100 * self.w[cmp & (classify(*a) != classify(*b))].sum() / self.w[cmp].sum())
        return out


def line(name, r):
    s = r["shares"]
    return (f"{name:30s} score {r['score']:5.1f}  forest/grass/desert {s[0]:5.1f} {s[1]:5.1f} {s[2]:5.1f}  "
            f"found {r['found']:5.1f}  right {r['right']:5.1f}")


# ---- the four jobs ---------------------------------------------------------------------------------------------------
def test():
    ok, out = True, {}
    for run, form in [("t42_acc_s1", "brovkin1997"), ("t42_acc_s2", "brovkin1997"), ("t42_acc_s3", "brovkin1997"),
                      ("t42_acc_s4", "brovkin1997"), ("t21_trial", "brovkin1997"), ("t21_trial_gdd", "gdd_a11")]:
        g = Grid(42 if "t42" in run else 21, PV / run)
        m, s = equilibrium(restart_climate(PV / run, g.shape), form), restart_map(PV / run, g.shape)
        d = max(abs(a - b)[g.land > 0].max() for a, b in zip(m, s))
        ok &= bool(d <= 1e-9)
        out[run] = float(d)
        print(f"1 exact {run:14s} {form:12s} largest difference {d:.2e} (limit 1e-9)")
    run = PV / "t42_acc_s3"
    g, s = Grid(42, run), restart_map(run, Grid(42, run).shape)
    for ln in (0.01, SNOW_LINE, 10.0):
        m = equilibrium(climate([run], ln))
        c, r = g.change(m, s), g.read(m)
        q = c["mean"] <= 0.02 and c["class_compared"] <= 4 and abs(r["score"] - 60.70) <= 1.5 and \
            abs(r["shares"][2] - g.read(s)["shares"][2]) <= 0.5
        if ln == SNOW_LINE:
            ok &= bool(q)
            out["monthly"] = {**c, "score": r["score"], "desert": r["shares"][2], "saved": g.read(s)}
        print(f"2 monthly way, snow line {ln:5.2f}: change {c}\n{line('   from monthly means', r)}")
    print(line("   saved map of jump 4", g.read(s)))
    g = Grid(21, PV / "t21_trial")
    c = observed(21)
    la, lo = np.meshgrid(g.lat, g.lon, indexing="ij")
    cls = np.load(REF / "t21/potveg_class.npy")
    q = (cls == 3) & (la >= 15) & (la <= 32) & ((lo >= 340) | (lo <= 40))
    w = gaussian_weights(*g.shape)[q]
    x = float(100 * w[v_star(c["gdd"], c["p"])[q] >= 0.2].sum() / w.sum())
    ok &= abs(x - 30) <= 1
    out["sahara_t21_observed"] = x
    print(f"3 observed climate, {q.sum()} T21 Sahara cells: {x:.1f} % at v* >= 0.2 (30 +- 1)")
    print("TEST", "PASSED" if ok else "FAILED")
    return ok, out


def pairs_of(run, span=2, first=7, count=6):
    return [[SMOOTH / run / f"y{y}" for y in range(a, a + span)] for a in range(first, first + count, span)]


def v1():
    g = Grid(42, CONTROL[0])
    sets = {"control (8-9)": CONTROL, "3a (8-9)": [LADDER / "rain/cam3/years"], "3b (8-9), beside": [LADDER / "rain/ifs/years"]}
    for run in ("12h", "2p4h"):
        sets[f"{run} (7-13)"] = [SMOOTH / run / f"y{y}" for y in range(7, 14)]
        for p, n in zip(pairs_of(run), ("7-8", "9-10", "11-12")):
            sets[f"{run} ({n})"] = p
    out = {}
    for form in ("brovkin1997", "gdd_a11"):
        print("\ntree rule", form)
        for k, runs in sets.items():
            r = out[f"{form} {k}"] = g.read(equilibrium(climate(runs), form))
            print(line(k, r))
    print("\ndesert share per box [%], map (reference)")
    for k in sets:
        print(f"{k:22s}" + "  ".join(f"{n} {a:.0f} ({b:.0f})" for n, (a, b) in out[f"brovkin1997 {k}"]["boxes"].items()))
    a, c = out["brovkin1997 3a (8-9)"], out["brovkin1997 control (8-9)"]
    f = [out[f"brovkin1997 12h ({n})"]["found"] for n in ("7-8", "9-10", "11-12")]
    gain, spread = a["found"] - c["found"], max(f) - min(f)
    verdict = ("They return" if a["found"] >= 50 and a["right"] >= 50 else
               "Partly" if a["found"] >= 25 and a["right"] >= 50 and gain >= 10 else "They do not")
    if gain < 2 * spread:
        verdict = "not separable"
    out["verdict"] = {"gain": gain, "spread": spread, "verdict": verdict}
    print(f"\ngain of found {gain:.1f} points, weather spread {spread:.1f}: {verdict.upper()}")
    # where the reference's deserts are not found
    m = equilibrium(climate(sets["3a (8-9)"]))
    miss = (g.ref == 3) & (classify(*m) != 3)
    c3 = climate(sets["3a (8-9)"])
    ob = observed(42)
    lon = (g.lon + 180) % 360 - 180
    for name, q in [("missed", miss), ("found", (g.ref == 3) & ~miss), ("false", (g.ref > 0) & (g.ref != 3) & (classify(*m) == 3))]:
        w = g.w * q
        print(f"3a {name}: {100 * w.sum() / g.w[g.ref > 0].sum():.1f} % of the land; rain {(w * c3['p']).sum() / w.sum():.0f}, "
              f"observed {(w * ob['p']).sum() / w.sum():.0f} mm/yr; Asia (45-190 E) {100 * (w * (lon >= 45)).sum() / w.sum():.0f} %")
    return out


def v2():
    g = Grid(42, CONTROL[0])
    ob, out = observed(42), {}
    for form in ("brovkin1997", "gdd_a11"):
        print("\ntree rule", form)
        r = out[f"{form} observed"] = g.read(equilibrium(ob, form))
        print(line("observed", r))
        for k, runs in {"control": CONTROL, "3a": [LADDER / "rain/cam3/years"]}.items():
            c = climate(runs)
            both = {**ob, "free": c["free"]}
            for n, x in {f"{k}": c, f"{k}, observed rain": {**c, "p": ob["p"]}, f"{k}, observed temp.": {**both, "p": c["p"]},
                         f"{k}, both, model's snow": both}.items():
                r = out[f"{form} {n}"] = g.read(equilibrium(x, form))
                print(line(n, r))
    r = out["brovkin1997 observed"]
    out["verdict"] = "The rule can do it" if r["score"] >= 60 and r["found"] >= 50 else "The rule is the limit"
    print("\ntable with the observed climate (rows reference, columns map, % of land):")
    for n, x in zip(("forest", "grass", "desert"), r["table"]):
        print(f"  {n:7s}" + "".join(f"{y:7.1f}" for y in x))
    print("boxes:", "  ".join(f"{n} {a:.0f} ({b:.0f})" for n, (a, b) in r["boxes"].items()))
    print(out["verdict"].upper())
    return out


def v3():
    g, out = Grid(42, CONTROL[0]), {"pairs": {}}
    for n, cnt in ((1, 7), (2, 6), (3, 6)):
        for run in ("12h", "2p4h"):
            ms = [equilibrium(climate(p)) for p in pairs_of(run, n, count=cnt)]
            cs = [g.change(a, b) for a, b in itertools.combinations(ms, 2)]
            out["pairs"][f"{run} {n}"] = cs
            print(f"{run:5s} means of {n} yr, {len(cs)} pairs: land mean "
                  + " ".join(f"{c['mean']:.4f}" for c in cs[:6]) + (" ..." if len(cs) > 6 else ""))
    keys = ("mean", "p95", "largest", "class_all", "class_compared")
    av = {n: {k: float(np.mean([c[k] for r in ("12h", "2p4h") for c in out["pairs"][f"{r} {n}"]])) for k in keys} for n in (1, 2, 3)}
    for n, a in av.items():
        print(f"mean of the pairs, {n} yr: " + ", ".join(f"{k} {x:.4f}" for k, x in a.items()))
    ratio = av[2]["mean"] / 0.052
    verdict = "Weather alone" if ratio >= 0.8 else "Mostly weather" if ratio >= 0.5 else "Not weather"
    print(f"ratio {ratio:.2f}: {verdict.upper()}")
    x = np.log([1, 2, 3])
    fit = {}
    for k in ("mean", "p95", "class_all"):
        b, a = np.polyfit(x, np.log([av[n][k] for n in (1, 2, 3)]), 1)
        fit[k] = {"power": float(b), **{str(n): float(np.exp(a + b * np.log(n))) for n in (5, 10, 20)}}
        print(f"{k}: power {b:.2f}; estimated for 5, 10, 20 yr: " + ", ".join(f"{fit[k][str(n)]:.4f}" for n in (5, 10, 20)))
    # noise of the six-hourly rain: exact against monthly climate of the same two years (jump 4)
    s3 = PV / "t42_acc_s3"
    noise = g.change(equilibrium(climate([s3])), restart_map(s3, g.shape))
    print(f"noise of the monthly way itself (jump 4): {noise}")
    # the coupled run's own climates
    last = {j: restart_climate(PV / f"t42_acc_s{s}", g.shape) for s, j in ((1, 1), (2, 3), (3, 4), (4, 6))}
    for s, j in ((2, 2), (4, 5)):
        whole = climate([PV / f"t42_acc_s{s}"])
        last[j] = {k: 2 * whole[k] - last[j + 1][k] for k in ("t", "gdd", "p")}
        last[j]["free"] = whole["free"]
    maps = {j: equilibrium(last[j]) for j in last}
    out["coupled_jumps"] = {f"{j - 1}-{j}": g.change(maps[j - 1], maps[j]) for j in range(2, 7)}
    for k, c in out["coupled_jumps"].items():
        print(f"coupled, map {k}: mean {c['mean']:.4f}, class {c['class_all']:.1f} %")
    run = [3, 4, 5, 6]
    out["running"] = {}
    prev = None
    for n in range(1, 5):
        m = equilibrium(mean_climate([last[j] for j in run[:n]]))
        r = g.read(m)
        c = g.change(prev, m) if prev else None
        out["running"][2 * n] = {"read": r, "change": c}
        print(line(f"mean of {2 * n} coupled years", r) + (f"  change {c['mean']:.4f}, largest {c['largest']:.2f}, "
                                                          f"class {c['class_all']:.1f} %" if c else ""))
        prev = m
    lag2 = {f"{a}-{b}": g.change(maps[a], maps[b])["mean"] for a, b in itertools.combinations(run, 2)}
    print("coupled maps, all pairs of jumps 3 to 6, land mean:", {k: round(x, 4) for k, x in lag2.items()})
    halves = g.change(equilibrium(mean_climate([last[3], last[4]])), equilibrium(mean_climate([last[5], last[6]])))
    print(f"coupled, separate means of 4 years (3+4 against 5+6): {halves}")
    out.update(average=av, ratio=ratio, verdict=verdict, fit=fit, noise=noise, coupled_pairs=lag2, halves=halves)
    return out


def figure():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import ListedColormap
    g = Grid(42, CONTROL[0])
    cm = ListedColormap(["#ffffff", "#1b7837", "#c2a83e", "#b2182b"])
    ms = [("control years 8-9 (untuned)", equilibrium(climate(CONTROL))),
          ("with evaporating rain, 3a, years 8-9 (untuned)", equilibrium(climate([LADDER / "rain/cam3/years"]))),
          ("observed climate", equilibrium(observed(42)))]
    fig, axs = plt.subplots(2, 2, figsize=(13, 7.4), constrained_layout=True)
    for ax, (t, m) in zip(axs.flat, ms + [("reference, Ramankutty & Foley (1999)", None)]):
        c = np.where(g.ref > 0, g.ref if m is None else classify(*m), 0)
        ax.imshow(np.roll(c, 64, axis=1), cmap=cm, vmin=-0.5, vmax=3.5, extent=[-180, 180, -90, 90], aspect="auto",
                  interpolation="nearest")
        ax.set_title(t)
        ax.set_ylim(-60, 85)
    h = [plt.Rectangle((0, 0), 1, 1, color=cm(i)) for i in (1, 2, 3)]
    fig.legend(h, ["forest", "grass", "desert"], loc="outside lower center", ncol=3)
    fig.suptitle("The model's plant rule on fixed climates, T42, no feedback of the plants (white: sea or left out)")
    p = ROOT / "docs/figures/PV/fixed_climate_deserts.png"
    fig.savefig(p, dpi=90)
    print(p)


def self_test():
    # Rust's published columns are covered by `test`; here the edges
    c = {"t": np.array([300.0, 300.0, 250.0, 300.0]), "gdd": np.array([9800.0, 9800.0, 0.0, 9800.0]),
         "p": np.array([0.0, 5000.0, 5000.0, 5000.0]), "free": np.array([1.0, 1.0, 1.0, 0.0])}
    f, v = equilibrium(c)
    assert f[0] == v[0] == 0 and v[1] == 1 and 0.8 < f[1] <= 0.95 and f[2] == 0 and f[3] == v[3] == 0
    f, v = equilibrium(c, "gdd_a11")
    assert f[0] == 0 and 0.8 < f[1] <= 0.95 and f[2] == 0 and v[2] == 1
    m = from_months(np.array([[263.15], [283.15]]), np.array([1.0]), np.array([[0.5], [9.0]]))
    assert abs(m["gdd"][0] - 365.25 * 5) < 1e-9 and m["free"][0] == 1 and abs(m["t"][0] - T0) < 1e-9
    g = object.__new__(Grid)
    g.land, g.w, g.shape = np.array([[1.0, 1.0, 0.0]]), np.array([[1.0, 3.0, 0.0]]), (1, 3)
    g.ref, g.lat, g.lon = np.array([[3, 1, 0]]), np.array([0.0]), np.array([0.0, 10.0, 20.0])
    r = g.read((np.array([[0.0, 0.0, 0.0]]), np.array([[0.0, 0.1, 0.0]])))
    assert r["found"] == 100 and r["right"] == 25 and r["shares"][2] == 100 and r["score"] == 25
    ch = g.change((np.zeros((1, 3)), np.zeros((1, 3))), (np.zeros((1, 3)), np.array([[0.0, 0.4, 1.0]])))
    assert abs(ch["mean"] - 0.3) < 1e-12 and ch["largest"] == 0.4 and ch["class_all"] == 75
    print("self-test: OK")


def main():
    a = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    a.add_argument("job", nargs="?", choices=["test", "v1", "v2", "v3", "figure"])
    a.add_argument("--self-test", action="store_true")
    o = a.parse_args()
    if o.self_test or not o.job:
        return self_test()
    if o.job == "figure":
        return figure()
    ok, out = test()
    if ok and o.job != "test":
        out = {"v1": v1, "v2": v2, "v3": v3}[o.job]()
    OUT.mkdir(parents=True, exist_ok=True)
    json.dump(out, open(OUT / f"{o.job if ok else 'test'}.json", "w"), indent=1)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
