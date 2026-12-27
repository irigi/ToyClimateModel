#!/usr/bin/env python3
"""P7 item 7, tilted planets: where a drift sits and how sure it is (docs/plans/investigation-dry-planet.md, E2). Information only.

    python tools/item7_drift.py trend PIECE ...    pieces of 10 years in order: trend per piece and over all, with its own error
    python tools/item7_drift.py bands PIECE ...    band means per piece, last less first, share of the warming; clear sky and clouds, globe
    python tools/item7_drift.py ahead PIECE ...    yearly net at the top against T_s: is there an end in sight?
    python tools/item7_drift.py budget BEFORE PIECE ...   heat budget of every piece from the last row of the one before (plan, F)
    python tools/item7_drift.py selftest"""
import json
import pathlib
import sys

import numpy as np

YEAR, NYR = 360 * 86400.0, 10
EDGES = [-90, -60, -30, 0, 30, 60, 90]
MAPS = ("ts", "asr", "olr", "sic", "clt", "pw", "precip", "evap")


def fit(x, y):
    """slope, its error (1 s.e., widened for the correlation of neighbouring residuals), that correlation."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    c = np.polyfit(x, y, 1)
    e = y - np.polyval(c, x)
    se = np.sqrt((e @ e) / (len(x) - 2) / ((x - x.mean()) ** 2).sum())
    r = max(0.0, float((e[1:] * e[:-1]).sum() / (e @ e))) if e @ e > 1e-20 else 0.0
    return c[0], se * np.sqrt((1 + r) / (1 - r)), r


def chance(x, y, n=4000):
    """Share of trendless series with the same memory whose slope lies as many of `fit`'s errors from zero as that of y. Added after the code review:
    over 10 to 20 years `fit`'s error is too small. Memory r corrected for its bias in short detrended series: r + (2 + 4 r) / n, at most 0.95."""
    s, e, c = fit(x, y)
    k = len(y)
    c = min(0.95, c + (2 + 4 * c) / k)
    g = np.random.default_rng(7).normal(size=(n, k + 200))
    for i in range(1, k + 200):
        g[:, i] += c * g[:, i - 1]
    f = [fit(x, z) for z in g[:, 200:]]
    return np.mean([abs(a) / b >= abs(s) / e for a, b, _ in f]), c


def years(run):
    """Annual means of the global rows of one 10-year piece, and the top flux and closure residual as tools/equilibrium.py has them."""
    run = pathlib.Path(run)
    meta = json.loads((run / "meta.json").read_text())
    assert meta["calendar"]["year"] == YEAR
    d = np.genfromtxt(run / "diagnostics.csv", delimiter=",", names=True)
    t = d["time_s"]
    end = round(t[-1] / YEAR)
    assert abs(t[-1] - end * YEAR) < 1 and len(t) == NYR * 360, (run, len(t))
    k = np.ceil(t / YEAR - 1e-9).astype(int) - 1 - (end - NYR)
    assert (np.bincount(k) == 360).all()
    ann = {n: np.bincount(k, weights=d[n]) / 360 for n in ("ts", "asr", "olr", "asr_cs", "olr_cs", "clt")}
    area = 4 * np.pi * meta["planet"]["radius"] ** 2
    rate = lambda n: (d[n][-1] - d[n][0]) / (t[-1] - t[0]) / area
    leak = rate("cum_toa_net") + rate("cum_ice_cap") + rate("cum_qflux") - rate("energy") - rate("latent_energy") - rate("surface_energy")
    return np.arange(end - NYR, end) + 0.5, ann, rate("cum_toa_net"), leak


def trend(runs):
    X, Y = [], []
    for r in runs:
        x, a, toa, leak = years(r)
        s, e, c = fit(x, a["ts"])
        print(f"{pathlib.Path(r).name:26s} years {x[0] - 0.5:.0f}-{x[-1] + 0.5:.0f}: mean {a['ts'].mean():.2f} K, trend {s:+.4f} +- {e:.4f} K/yr (neighbouring years r {c:.2f}); top less residual {toa - leak:+.3f} W m-2")
        X.append(x), Y.append(a["ts"])
    x, y = np.concatenate(X), np.concatenate(Y)
    assert (np.diff(x) == 1).all(), "pieces must follow each other"
    s, e, c = fit(x, y)
    print(f"all, years {x[0] - 0.5:.0f}-{x[-1] + 0.5:.0f}: trend {s:+.4f} +- {e:.4f} K/yr (r {c:.2f}), {abs(s) / e:.1f} errors from zero")
    q, c = chance(x, y)
    print(f"by simulation: {100 * q:.1f} % of trendless series with memory r {c:.2f} show as strong a trend")
    s10 = [np.polyfit(np.arange(10.0), y[i:i + 10], 1)[0] for i in range(len(y) - 9)]
    print(f"trend of every run of 10 years inside: {min(s10):+.3f} to {max(s10):+.3f} K/yr; year to year scatter about the line {np.std(y - np.polyval(np.polyfit(x, y, 1), x), ddof=2):.2f} K")


def bands(runs):
    R = []
    for r in map(pathlib.Path, runs):
        g = json.loads((r / "meta.json").read_text())["grid"]
        lat, w = np.degrees(np.array(g["lat"])), np.array(g["weights"])
        f = {n: np.load(r / f"climatology/mean_{n}.npy").astype(float).mean(-1) for n in MAPS}
        f["net"] = f["asr"] - f["olr"]
        R.append(f)
    w = w / w.sum()
    masks = [(f"{a:+d} to {b:+d}", (lat > a) & (lat < b)) for a, b in zip(EDGES, EDGES[1:])] + [("globe", lat > -99)]
    for n in (*MAPS, "net"):
        print(f"\n{n:8s}" + "".join("%10s" % pathlib.Path(r).name.split("_")[-1] for r in runs) + "   last-first" + ("  share of the globe's change" if n in ("ts", "net", "asr", "olr") else ""))
        tot = w @ (R[-1][n] - R[0][n])
        for name, m in masks:
            v = [np.average(f[n][m], weights=w[m]) for f in R]
            share = (w[m] @ (R[-1][n] - R[0][n])[m]) / tot
            print(f"{name:12s}" + "".join("%10.4g" % x if n in ("sic", "clt", "precip", "evap") else "%10.2f" % x for x in v) + "%12.4g" % (v[-1] - v[0]) + ("%10.0f %%" % (100 * share) if n in ("ts", "net", "asr", "olr") else ""))
    print("\nglobe from diagnostics.csv, W m-2 (cloud = with clouds less clear sky, + warms)")
    rows = []
    for r in runs:
        _, a, toa, leak = years(r)
        m = {k: v.mean() for k, v in a.items()}
        rows.append([m["ts"], m["asr_cs"], -m["olr_cs"], m["asr"] - m["asr_cs"], m["olr_cs"] - m["olr"], m["asr"] - m["olr"], toa, leak])
    rows = np.array(rows)
    for i, n in enumerate(("T_s", "sunlight kept, clear", "- longwave out, clear", "cloud, sunlight", "cloud, longwave", "net, mean of rows", "net, accumulated", "closure residual")):
        print(f"{n:24s}" + "".join("%9.2f" % x for x in rows[:, i]) + "   last-first %+.2f" % (rows[-1, i] - rows[0, i]))


def exact(runs):
    """Yearly net at the top from the accumulated flux (every step), less the closure residual. Added after `ahead` had been read once: the rows are
    single steps, one a day, and their 10-year means miss the accumulated flux by up to 0.2 W m-2. Second result: the heat of ice above the cap. The first year of the first piece is left out."""
    t, q, leak, cap, area = [], [], [], [], None
    for r in map(pathlib.Path, runs):
        d = np.genfromtxt(r / "diagnostics.csv", delimiter=",", names=True)
        area = 4 * np.pi * json.loads((r / "meta.json").read_text())["planet"]["radius"] ** 2
        m = np.isclose(d["time_s"] / YEAR % 1, 0, atol=1e-9) | np.isclose(d["time_s"] / YEAR % 1, 1, atol=1e-9)
        t.extend(d["time_s"][m] / YEAR), q.extend(d["cum_toa_net"][m]), cap.extend(d["cum_ice_cap"][m]), leak.extend([years(r)[3]] * m.sum())
    assert len(t) == NYR * len(runs) and np.allclose(np.diff(t), 1)
    return np.diff(q) / YEAR / area - np.array(leak[1:]), np.diff(cap) / YEAR / area


def ahead(runs):
    T, N = [], []
    for r in runs:
        _, a, toa, leak = years(r)
        T.append(a["ts"]), N.append(a["asr"] - a["olr"] - leak)
    T, N = np.concatenate(T), np.concatenate(N)
    s, e, c = fit(T, N)
    print(f"net at the top less residual against T_s, {len(T)} years: slope {s:+.3f} +- {e:.3f} W m-2 K-1 (r {c:.2f}); mean {N.mean():+.3f} W m-2")
    x, cap = exact(runs)
    out = []
    for name, y in (("the same from the accumulated flux (decides)", x), ("with the heat of ice above the cap: what goes into the stores", x + cap)):
        a, b, c = fit(T[1:], y)
        q, _ = chance(T[1:], y)
        out.append((a, b))
        print(f"{name}: slope {a:+.3f} +- {b:.3f} W m-2 K-1 (r {c:.2f}; as strong by chance {100 * q:.0f} %); mean {y.mean():+.3f} W m-2")
        if a + 2 * b < 0:
            end = T[1:].mean() - y.mean() / a
            print(f"    zero at {end:.1f} K, {end - T[-10:].mean():+.1f} K from the last ten years' mean; time scale of a 50 m slab {2e8 / -a / YEAR:.0f} years")
        else:
            print("    no slope below zero by two errors: the end cannot be estimated")
    return out[0]


def row(run):
    """Last row of diagnostics.csv."""
    a = (pathlib.Path(run) / "diagnostics.csv").read_text().splitlines()
    return dict(zip(a[0].split(","), map(float, a[-1].split(","))))


def store(run):
    """Global means from the restart: mixed-layer temperature [K], ice [m], snow on ice [kg m-2], T_s of the last row."""
    run = pathlib.Path(run)
    g = json.loads((run / "meta.json").read_text())["grid"]
    w = np.array(g["weights"]) / np.sum(g["weights"]) / len(g["lon"])
    out = []
    for n in ("t_ml", "ice_h", "ice_snow"):
        z = np.load(run / f"restart/grid_{n}.npy")
        out.append(float((np.stack([z.real, z.imag], -1).ravel().reshape(len(w), -1) * w[:, None]).sum()))
    return np.array(out)


OCEAN, LF, RHO_ICE = 2e8, 3.34e5, 917.0  # J m-2 K-1 (50 m, 1000 kg m-3, 4000 J kg-1 K-1); surface/mod.rs


def budget(runs):
    """dE = N (top) + I (ice thrown away above 3 m) + C (made by the model); W m-2, everything exact over whole pieces."""
    R = []
    for a, b in zip(runs, runs[1:]):
        r0, r1 = row(a), row(b)
        area = 4 * np.pi * json.loads((pathlib.Path(b) / "meta.json").read_text())["planet"]["radius"] ** 2
        dt = r1["time_s"] - r0["time_s"]
        assert abs(dt - NYR * YEAR) < 1, (a, b, dt)
        d = {k: (r1[k] - r0[k]) / dt / area for k in ("cum_toa_net", "cum_sfc_net", "cum_ice_cap", "cum_qflux", "energy", "latent_energy", "surface_energy", "cum_diffusion_ke")}
        s = (store(b) - store(a)) / dt
        N, F, I = d["cum_toa_net"], d["cum_sfc_net"], d["cum_ice_cap"]
        atm = d["energy"] + d["latent_energy"]
        R.append([N, I, d["cum_qflux"], atm, d["surface_energy"], atm + d["surface_energy"], atm - (N - F), d["surface_energy"] - F - I - d["cum_qflux"], OCEAN * s[0], -LF * RHO_ICE * s[1], -LF * s[2], s[0] * YEAR, d["cum_diffusion_ke"] / 2])  # the column adds the loss of a double step (2 dt) at every step dt; half of it is the rate
    R = np.array(R)
    names = ("N, net at the top", "I, ice above the cap", "q-flux", "store: air", "store: surface", "S, all stores", "C, made in the air", "C, made at the surface", "of it: mixed layer", "of it: ice melted", "of it: snow on ice", "mixed layer [K/yr]", "(smoothed wind, as heat)")
    print(f"{'':24s}" + "".join("%9s" % pathlib.Path(r).name.split("_")[-1] for r in runs[1:]) + "      all")
    for i, n in enumerate(names):
        print(f"{n:24s}" + "".join("%9.3f" % x for x in R[:, i]) + "%9.3f" % R[:, i].mean())
    S, C = R[:, 5], R[:, 6] + R[:, 7]
    print(f"{'C / S':24s}" + "".join("%9.2f" % x for x in C / S) + "%9.2f" % (C.mean() / S.mean()))
    miss = R[:, 4] - R[:, 8:11].sum(1)
    print("surface store less mixed layer, ice and snow: " + " ".join("%+.4f" % x for x in miss))
    if not all("o23p5" in str(x) for x in runs):
        print("no verdict: the rule was written for 23.5 degrees")
        return
    leak = [n for n, t in (("C above 0.3 W m-2", abs(C.mean()) > 0.3), ("C at least half of S", abs(S.mean()) > 0.1 and abs(C.mean()) >= 0.5 * abs(S.mean())),
                           ("C grows by more than 0.05 W m-2 over the pieces", len(C) > 1 and abs(C[-1] - C[0]) > 0.05), ("the surface does not close to 0.02 W m-2", max(np.abs(R[:, 7]).max(), np.abs(miss).max()) > 0.02)) if t]
    if leak:
        print("BY THE RULE: looks like a leak (" + "; ".join(leak) + ")")
        return
    print("no sign of a leak by the rule")
    part = R[:, 8].mean() / S.mean()
    a, b = ahead(runs[1:])
    slow = abs(part - 1) <= 0.15 and a + 2 * b < 0
    print(f"mixed layer / S {part:.2f} (0.85 to 1.15 asked), slope {a:+.3f} +- {b:.3f}. BY THE RULE: {'slow adjustment' if slow else 'cannot be told from the saved output'}")


def selftest():
    x = np.arange(20.0)
    s, e, r = fit(x, 0.03 * x + 5)
    assert abs(s - 0.03) < 1e-12 and e < 1e-9
    g = np.random.default_rng(1)
    z = []
    for _ in range(2000):
        s, e, _ = fit(x, g.normal(size=20))
        z.append(abs(s) > 2 * e)
    assert 0.02 < np.mean(z) < 0.09, np.mean(z)
    old, new = [], []
    for _ in range(200):  # no trend, memory 0.5, 20 years
        y = g.normal(size=120)
        for i in range(1, 120):
            y[i] += 0.5 * y[i - 1]
        s, e, _ = fit(x, y[-20:])
        old.append(abs(s) > 2 * e), new.append(chance(x, y[-20:], 200)[0] < 0.05)
    print("no trend, memory 0.5, 20 years, called a drift: two errors %.0f %%, simulation below 5 %% %.0f %%" % (100 * np.mean(old), 100 * np.mean(new)))
    assert np.mean(new) < np.mean(old)
    print("selftest: as expected; white noise is called a drift in %.1f %% of the draws" % (100 * np.mean(z)))


if __name__ == "__main__":
    {"trend": trend, "bands": bands, "ahead": ahead, "budget": budget}[sys.argv[1]](sys.argv[2:]) if sys.argv[1] != "selftest" else selftest()
