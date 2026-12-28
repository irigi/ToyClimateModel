#!/usr/bin/env python3
"""Added AFTER the 12 h years were read (question 326): no row here has a word fixed beforehand. Information only.

    P=/home/blue-whale/Projects/ToyClimateModel/.venv/bin/python
    $P tools/earth_smoothing_after.py RUN health | noise | rain | clouds

health: energy made in the air year by year (scorecard's sum: change of energy and vapour minus top minus surface; + = made),
days by largest Courant number, strongest wind. noise: roughness from cell to cell and share of the shortest waves in mean maps.
rain: the driest class. clouds: cover by level and latitude. Chance: the two pairs of equal years, one year against one, /sqrt(2): the chance error of
two years against two.
"""
import json
import pathlib
import sys

import earth_smoothing as es  # first: it limits the threads
import numpy as np

pr, ls = es.pr, es.ls
CTRL, PAIRS = pr.CONTROL, pr.SAME


def compare(name, f, run, digits=3):
    a, b = f([run]), f(CTRL)
    v = []
    for p in PAIRS:
        try:
            v.append([f([y]) for y in p])
        except FileNotFoundError:  # step 0 saved no mean vertical motion: step 1's pair only
            pass
    s = (sum((x - y) ** 2 for x, y in v) / (2 * len(v))) ** 0.5
    print(f"| {name} | {a:.{digits}f} | {b:.{digits}f} | {a - b:+.{digits}f} | {s:.{digits}f} | " + " ".join(f"{y:.{digits}f}" for p in v for y in p) + " |")


def health(run):
    for p in [run, *CTRL, *PAIRS[1], ls.GATE]:
        meta = json.loads((p / "meta.json").read_text())
        area = 4 * np.pi * meta["planet"]["radius"] ** 2
        g = np.genfromtxt(p / "diagnostics.csv", delimiter=",", names=True)
        t = g["time_s"] / 86400
        E = g["energy"] + g["latent_energy"] - g["cum_toa_net"] + g["cum_sfc_net"]
        first = json.loads((p / "run_health.json").read_text())["first_day"]
        out = []
        n = int(round((t[-1] - first) / ls.YEAR))
        for y in range(n):
            i, j = (np.argmin(abs(t - (first + (y + q) * ls.YEAR))) for q in (0, 1))
            out.append(f"{first / ls.YEAR + y + 1:.0f}: {(E[j] - E[i]) / ((t[j] - t[i]) * 86400) / area:+.4f}")
        d = np.array(json.loads((p / "run_health.json").read_text())["daily_courant_max"])
        dv = np.array(json.loads((p / "run_health.json").read_text()).get("daily_vertical_courant_max") or [np.nan])
        k = 365.25 / len(d)
        print(f"{p.parent.name}/{p.name}: energy made, W m-2, by year {', '.join(out)}\n   days a year with Courant above 0.65 {(d > .65).sum() * k:.1f}, 0.7 {(d > .7).sum() * k:.1f}, 0.75 {(d > .75).sum() * k:.1f}; "
              f"median day {np.median(d):.3f}; days with vertical above 0.6 {(dv > .6).sum() * k:.1f}, 0.7 {(dv > .7).sum() * k:.1f}; days above 0.75: {[round(first + i) for i in np.where(d > .75)[0]]}; vertical above 0.7: {[round(first + i) for i in np.where(dv > .7)[0]]}")


def neighbours(x):
    p = np.pad(x, ((1, 1), (0, 0)), constant_values=np.nan)
    return np.nanmean([np.roll(p, (j, i), (0, 1))[1:-1] for j in (-1, 0, 1) for i in (-1, 0, 1) if i or j], 0)


def rough(x, m):
    """Root mean square of cell minus its eight neighbours."""
    return float(np.sqrt(((x - neighbours(x)) ** 2 * ls.W * m).sum() / (ls.W * m).sum()))


def noise(run):
    mp = lambda n, k=None: lambda ps: np.mean([(lambda a: a if k is None else a[k])(np.load(p / f"climatology/mean_{n}.npy")).astype(float) for p in ps], 0)  # noqa: E731
    half = np.array(json.loads((run / "meta.json").read_text())["config"]["sigma_half"])
    full = (half[1:] + half[:-1]) / 2
    oro = np.load(sorted((run / "fields").glob("orog_*.npy"))[0]).astype(float)
    top = oro.copy()  # highest ground within three cells
    for _ in range(3):
        q = np.pad(top, ((1, 1), (0, 0)), mode="edge")
        top = np.max([np.roll(q, (j, i), (0, 1))[1:-1] for j in (-1, 0, 1) for i in (-1, 0, 1)], 0)
    sea = ls.LAND < 0.01
    low = (abs(ls.LAT) < 60)[:, None]
    near, far = sea & low & (top > 1500), sea & low & (top < 300)
    flat = low & (top < 500)
    P, _ = es.legendre(np.sin(np.radians(ls.LAT)))
    w = np.polynomial.legendre.leggauss(64)[1]

    def share(x):
        F = np.fft.rfft(x, axis=-1) / 128
        e = np.array([sum((1 if m == 0 else 2) * abs((F[:, m] * w * P[m][l]).sum()) ** 2 for m in range(l + 1)) for l in range(1, es.M + 1)])
        return float(100 * e[35:].sum() / e.sum())
    print("cells: sea near high ground", near.sum(), "open sea", far.sum(), "low ground and sea", flat.sum())
    print("| mean of the two years | 12 h | 2.4 h | change | chance error | single years: step 1, step 1, step 0, step 0 |\n|---|---|---|---|---|---|")
    rain = mp("precip")
    D = 86400
    compare("rain, cell against neighbours, low ground and sea, mm/day", lambda ps: rough(rain(ps) * D, flat), run)
    compare("the same, sea near high ground", lambda ps: rough(rain(ps) * D, near), run)
    compare("the same, open sea", lambda ps: rough(rain(ps) * D, far), run)
    compare("rain, share of variance in l 36-42, %", lambda ps: share(rain(ps)), run)
    for s in (0.85, 0.5):
        k = int(np.argmin(abs(full - s)))
        om = mp("omega", k)
        compare(f"vertical motion at sigma {full[k]:.2f}, cell against neighbours, sea near high ground, hPa/day", lambda ps: rough(om(ps) * 864, near), run, 2)
        compare("the same, open sea", lambda ps: rough(om(ps) * 864, far), run, 2)
        compare("the same, share of variance in l 36-42, %", lambda ps: share(om(ps)), run, 2)
    from scorecard import storm_index
    compare("storm index G of the mean map", lambda ps: storm_index(rain(ps), oro)[0], run)

    def inst(ps, v, k, m):  # single moments, 10 a year
        r = []
        for p in ps:
            f = [np.load(q)[k].astype(float) for q in sorted((p / "fields").glob(f"{v}_[0-9]*.npy"))[-73 * len(ls.Run(p).years):][::7]]
            r += [rough(x, m) ** 2 for x in f]
        return float(np.sqrt(np.mean(r)))
    k = int(np.argmin(abs(full - 0.5)))
    k2 = int(np.argmin(abs(full - 0.2)))
    compare("single moments: vertical motion at 0.5, open sea, hPa/day", lambda ps: inst(ps, "omega", k, far) * 864, run, 1)
    compare("the same, sea near high ground", lambda ps: inst(ps, "omega", k, near) * 864, run, 1)
    compare("single moments: temperature at 0.2, cell against neighbours, 60S-60N, K", lambda ps: inst(ps, "t", k2, np.broadcast_to(low, sea.shape)), run)


def rain(run):
    REF = pr.REF if hasattr(pr, "REF") and pr.REF else pr.reference()
    d, ok = REF["driest"], REF["ok"]
    pm = lambda ps: np.mean([np.load(p / "climatology/monthly_precip.npy").astype(float) for p in ps], 0).mean(0) * 86400 * 365.25  # noqa: E731
    obs = REF["pr"].mean(0) * pr.ls.MM * 365.25
    print("driest class, cells", int(d.sum()), "observed", pr.mean(obs, d), "all land", pr.mean(obs, ok))
    compare("rain, driest class, mm/yr", lambda ps: float(pr.mean(pm(ps), d)), run, 1)
    compare("rain, all land, mm/yr", lambda ps: float(pr.mean(pm(ps), ok)), run, 1)
    for n, b in REF["box"].items():
        compare(f"{n} (observed {pr.mean(obs, b):.0f})", lambda ps: float(pr.mean(pm(ps), b)), run, 0)
    mp = pr.snapshot_maps()[0]
    print("gate years 2-6 from snapshots, driest class:", [round(float(pr.mean(mp[y][0].mean(0) * ls.MM * 365.25, d)), 1) for y in mp])
    q = pm([run]) - pm(CTRL)
    i = np.argsort(-abs(np.where(d, q, 0) * ls.W).ravel())[:8]
    print("largest changes in the driest class:", [(round(float(ls.LAT[k // 128]), 0), round(float(ls.LON[k % 128]), 0), round(float(q.ravel()[k]), 0), round(float(pm(CTRL).ravel()[k]), 0)) for k in i])
    f = lambda p: [np.load(x) for x in sorted((p / "fields").glob("precip_[0-9]*.npy"))][-73 * len(ls.Run(p).years):]  # noqa: E731
    for p in (run, *CTRL):
        x = np.array(f(p)).reshape(len(ls.Run(p).years), 73, 64, 128).astype(float) * 86400 * 365.25
        print(p.parent.name, p.name, "driest class by year from snapshots", [round(float(pr.mean(y.mean(0), d)), 1) for y in x])


def clouds(run):
    half = np.array(json.loads((run / "meta.json").read_text())["config"]["sigma_half"])
    full = (half[1:] + half[:-1]) / 2

    def get(ps, v):
        return np.mean([np.mean([np.load(q).astype(float).mean(-1) for q in sorted((p / "fields").glob(f"{v}_[0-9]*.npy"))[-73 * len(ls.Run(p).years):]], 0) for p in ps], 0)
    w = ls.W[:, 0]
    for v, u, s in (("cl", "%", 100), ("rh", "%", 100), ("t", "K", 1)):
        a, b = get([run], v) * s, get(CTRL, v) * s
        if v == "rh" and b.max() > 1000:
            a, b = a / 100, b / 100
        print(f"{v} [{u}]: sigma | 12 h | 2.4 h | change: globe, 20S-20N, 40-60 both, 60-90 both")
        for k in range(len(full)):
            m = lambda x, q: float((x[k] * w * q).sum() / (w * q).sum())  # noqa: E731
            L = abs(ls.LAT)
            print(f"  {full[k]:.3f} | {m(a, L >= 0):.2f} | {m(b, L >= 0):.2f} | " + " ".join(f"{m(a - b, q):+.2f}" for q in (L >= 0, L < 20, (L >= 40) & (L < 60), L >= 60)))


if __name__ == "__main__":
    {"health": health, "noise": noise, "rain": rain, "clouds": clouds}[sys.argv[2]](pathlib.Path(sys.argv[1]).resolve())
