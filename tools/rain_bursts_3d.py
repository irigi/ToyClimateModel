#!/usr/bin/env python3
"""3-D reading of docs/plans/rain-bursts.md (section 3).

    tools/rain_bursts_3d.py cases DIR          write the two cases and the one-step template case
    tools/rain_bursts_3d.py twin RESTART OUT   copy a restart with its temperature changed by 1e-8 of itself
    tools/rain_bursts_3d.py read DIR           DIR/{a15,b15,a7,b7}: the four runs, every step
    tools/rain_bursts_3d.py more DIR           the same runs, added after the first reading
    tools/rain_bursts_3d.py long DIR           section 6: the longer pair

Rules and limits are those of the plan.
"""
import json
import pathlib
import re
import shutil
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
FIELDS = ["precip_conv", "precip_ls", "conv_active", "conv_skipped", "cape", "clt", "olr", "huss", "land"]
DAYS, DROP, BLOCK = 20, 5, 5
DT = {"15": 15.0, "7": 7.5}


def cases(d):
    d.mkdir(parents=True, exist_ok=True)
    t = (ROOT / "cases/bench/q56/t42_gate_x81.toml").read_text()
    t = re.sub(r"\[\[stations\]\]\n(?:[^\n\[]+\n)*", "", t)
    t = re.sub(r"\n\[climatology\]\n(?:(?!\n\[).)*", "\n", t, flags=re.S)
    t = re.sub(r"(?m)^station_\w+ = .*\n", "", t)
    t, n = re.subn(r"(?m)^output_fields = .*$", f"output_fields = {json.dumps(FIELDS)}", t)
    assert n == 1
    for k, dt in DT.items():
        x, n = re.subn(r'(?m)^dt = "15min"$', f'dt = "{dt}min"', t)
        x, m = re.subn(r'(?m)^output_every = .*$', f'output_every = "{dt}min"', x)
        assert n == m == 1
        (d / f"gate_{k}.toml").write_text(x)
    print("cases written")


def twin(src, out):
    shutil.copytree(src, out)
    g = np.random.default_rng(278)
    n = 0
    for f in sorted(out.glob("*_tmp_[0-9]*.npy")):
        x = np.load(f)
        np.save(f, x * (1.0 + 1e-8 * g.standard_normal(x.shape)))
        n += 1
    assert n > 0, "no temperature arrays"
    print(n, "temperature arrays changed")


def load(run, name, dt):
    files = sorted((run / "fields").glob(f"{name}_[0-9]*.npy"), key=lambda f: int(f.stem.rsplit("_", 1)[1]))
    per = int(round(1440 / dt))
    return np.stack([np.load(f)[SEA] for f in files[-(DAYS - DROP) * per:]]).astype(np.float64)


def runs_of(on):
    e = np.diff(np.r_[0, on.astype(np.int8), 0])
    a, b = np.flatnonzero(e == 1), np.flatnonzero(e == -1)
    return a, b - a


def events(p, dt):
    """`p`: rain [mm/day], (steps, points)."""
    length, share, gaps = [], np.zeros(3), []
    for j in range(p.shape[1]):
        x = p[:, j]
        a, n = runs_of(x > 1.0)
        if len(a) == 0:
            continue
        s = np.add.reduceat(x, np.c_[a, np.minimum(a + n, len(x) - 1)].ravel())[::2] if a[-1] + n[-1] < len(x) else \
            np.array([x[i:i + k].sum() for i, k in zip(a, n)])
        length.append(n)
        share += [s.sum(), s[n == 1].sum(), s[n <= 2].sum()]
        gaps.append(np.diff(a))
    n, g = np.concatenate(length), np.concatenate(gaps)
    return dict(on=(p > 1).mean(), events=len(n), length=n.mean(), single=share[1] / share[0], short=share[2] / share[0],
                wait_steps=g.mean(), wait_h=g.mean() * dt / 60, median_h=np.median(g) * dt / 60,
                rate=p[p > 1].mean())


def autocorrelation(p, lags):
    x = p[:, p.mean(0) > 1.0]
    x = x - x.mean(0)
    v = (x * x).mean(0)
    return np.array([((x[:-k] * x[k:]).mean(0) / v).mean() for k in lags])


def read(d):
    global SEA
    first = next(iter(sorted((d / "a15/fields").glob("land_*.npy"))))
    land = np.load(first)
    nlat, nlon = land.shape
    lat = np.degrees(np.arcsin(np.polynomial.legendre.leggauss(nlat)[0][::-1]))
    SEA = (np.abs(lat)[:, None] <= 20) & (land == 0)
    w = np.broadcast_to(np.cos(np.radians(lat))[:, None], land.shape)[SEA]
    w = w / w.sum()
    print(f"{SEA.sum()} all-sea points, 20 S - 20 N; days {DROP + 1} - {DAYS}, every step")
    lags = [*range(1, 17), 20, 24, 32, 48, 64]
    ev, mean, block = {}, {}, {}
    for r in ("a15", "b15", "a7", "b7"):
        dt = DT[r[1:]]
        c, s = (86400 * load(d / r, n, dt) for n in ("precip_conv", "precip_ls"))
        clt, olr = (load(d / r, n, dt) for n in ("clt", "olr"))
        ev[r] = {"conv": events(c, dt), "ls": events(s, dt), "all": events(c + s, dt)}
        per = int(round(1440 / dt)) * BLOCK
        blocks = [slice(i * per, (i + 1) * per) for i in range((DAYS - DROP) // BLOCK)]

        def m(b):
            pc, ps = (c[b] @ w).mean(), (s[b] @ w).mean()
            return [pc + ps, pc / (pc + ps), (clt[b] @ w).mean(), (olr[b] @ w).mean()]

        mean[r] = m(slice(None))
        block[r] = np.array([m(b) + [events(c[b], dt)["wait_h"]] for b in blocks])
        print(f"\n{r}: dt {dt} min")
        for k, e in ev[r].items():
            print(f"  {k:5s}", "  ".join(f"{a} {v:.3g}" for a, v in e.items()))
        for k, x in (("conv", c), ("all", c + s)):
            a = autocorrelation(x, lags)
            half = next((g for g, v in zip(lags, a) if v < 0.5 * a[0]), None)
            print(f"  autocorrelation {k}: H = {half} steps = {half * dt / 60 if half else float('nan'):.2f} h")
            print("    lag  ", " ".join(f"{g:5d}" for g in lags))
            print("    value", " ".join(f"{v:5.2f}" for v in a))
    dif = np.concatenate([block["a7"] - block["a15"], block["b7"] - block["b15"]])
    ratio = np.concatenate([block["a7"][:, 4] / block["a15"][:, 4], block["b7"][:, 4] / block["b15"][:, 4]])
    n = len(dif)
    r, er = ratio.mean(), ratio.std(ddof=1) / n**0.5
    s15, s7 = (np.mean([ev[a + k]["conv"]["short"] for a in "ab"]) for k in ("15", "7"))
    print(f"\nShare of convective rain in events of at most 2 steps: {s15:.3f} (15 min), {s7:.3f} (7.5 min)")
    print(f"Time between starts, 7.5 / 15 min: r = {r:.3f} ± {2 * er:.3f}")
    if s15 >= 0.5 and s7 >= 0.5 and r + 2 * er <= 0.71:
        v = "IT DOES IT TOO"
    elif s15 <= 0.25 or r - 2 * er >= 0.71:
        v = "IT DOES NOT"
    else:
        v = "UNDECIDED"
    print("Verdict:", v)
    print("\nMeans over the points, 7.5 against 15 min")
    base = np.mean([mean["a15"], mean["b15"]], axis=0)
    for j, (name, lim) in enumerate([("rain mm/day", 0.05 * base[0]), ("convective share", 0.05), ("cloud cover", 0.01), ("OLR W/m2", 1.0)]):
        m, e = dif[:, j].mean(), dif[:, j].std(ddof=1) / n**0.5
        v = "YES" if abs(m) - 2 * e > lim else "no" if abs(m) + 2 * e <= lim else "undecided"
        if 2 * e > lim:
            v += f" (cannot be settled in {DAYS} days; about {(DAYS - DROP) * (2 * e / lim) ** 2 * 1.0:.0f}+ days needed)"
        print(f"  {name:18s} {base[j]:8.3f}  d {m:+8.3f} ± {2 * e:.3f}  limit {lim:.3f}  {v}")


def more(d):
    """Added after the first reading: spectrum by cell, waiting times, single blocks. No verdict rests on it."""
    global SEA
    land = np.load(next(iter(sorted((d / "a15/fields").glob("land_*.npy")))))
    lat = np.degrees(np.arcsin(np.polynomial.legendre.leggauss(land.shape[0])[0][::-1]))
    SEA = (np.abs(lat)[:, None] <= 20) & (land == 0)
    w = np.broadcast_to(np.cos(np.radians(lat))[:, None], land.shape)[SEA]
    w = w / w.sum()
    edges = [2, 2.5, 4, 8, 12, 16, 24, 48, 96, 1e9]
    hours = [0, 0.5, 1, 2, 4, 8, 24, 1e9]
    for r in ("a15", "b15", "a7", "b7"):
        dt = DT[r[1:]]
        c, s = (86400 * load(d / r, n, dt) for n in ("precip_conv", "precip_ls"))
        print(f"\n{r}")
        for k, x in (("conv", c), ("all", c + s)):
            f = np.abs(np.fft.rfft(x - x.mean(0), axis=0)) ** 2
            period = len(x) / np.maximum(np.arange(len(f)), 1e-9)
            f = f[1:].sum(1) / f[1:].sum()
            period = period[1:]
            print(f"  variance {k:4s} by period in steps:", "  ".join(
                f"{a:g}-{b:g}: {f[(period >= a) & (period < b)].sum():.2f}" for a, b in zip(edges[:-1], edges[1:])))
            print(f"  {'':13s} by period in hours:", "  ".join(
                f"{a:g}-{b:g}: {f[(period * dt / 60 >= a) & (period * dt / 60 < b)].sum():.2f}" for a, b in zip(hours[:-1], hours[1:])))
        g = np.concatenate([np.diff(runs_of(c[:, j] > 1)[0]) for j in range(c.shape[1])])
        print("  waiting time of conv. events, share by steps:", "  ".join(
            f"{a}-{b - 1}: {((g >= a) & (g < b)).mean():.2f}" for a, b in zip([2, 4, 8, 12, 16, 24, 48, 96], [4, 8, 12, 16, 24, 48, 96, 10**6])))
        act = (c.mean(0) > 1).mean()
        per = int(round(1440 / dt)) * BLOCK
        print(f"  points with more than 1 mm/day of convective rain in the mean: {act:.2f}")
        print("  blocks of 5 days: rain", " ".join(f"{((c + s)[i:i + per] @ w).mean():.2f}" for i in range(0, len(c), per)),
              " convective", " ".join(f"{(c[i:i + per] @ w).mean():.3f}" for i in range(0, len(c), per)))


def long(d):
    """Section 6: days 21-85 judged, days 6-85 beside. Runs DIR/{a15,...} (first part), DIR/{a15,...}_long."""
    land = np.load(next(iter(sorted((d / "a15/fields").glob("land_*.npy")))))
    lat = np.degrees(np.arcsin(np.polynomial.legendre.leggauss(land.shape[0])[0][::-1]))
    trop = np.abs(lat)[:, None] <= 20
    cos = np.broadcast_to(np.cos(np.radians(lat))[:, None], land.shape)
    masks = {"sea": trop & (land == 0), "land": trop & (land > 0.5), "globe": np.ones(land.shape, bool)}
    sea = masks["sea"]
    print({k: int(m.sum()) for k, m in masks.items()}, "points")
    rows = ["rain mm/day", "convective share", "cloud cover", "OLR W/m2", "large-scale rain, sea", "convective rain, sea",
            "rain, tropical land", "rain, globe", "large-scale rain, globe", "convective rain, globe"]

    def series(r):
        """Per step: conv, ls, clt, olr over the sea; conv, ls over land and globe. And sea points' convective rain."""
        dt, out, pts = DT[r[1:]], [], {"precip_conv": [], "precip_ls": []}
        per = int(round(1440 / dt))
        for run, days in ((d / r, DAYS - DROP), (d / f"{r}_long", 65)):
            cols = []
            for n in ("precip_conv", "precip_ls", "clt", "olr"):
                files = sorted((run / "fields").glob(f"{n}_[0-9]*.npy"), key=lambda f: int(f.stem.rsplit("_", 1)[1]))
                files = files[-days * per:]
                assert len(files) == days * per, (run, n, len(files))
                rain = 86400.0 if n.startswith("precip") else 1.0
                which = masks if n.startswith("precip") else {"sea": sea}
                got = np.empty((len(files), len(which)))
                keep = np.empty((len(files), sea.sum()), np.float32) if rain > 1 else None
                for i, f in enumerate(files):
                    x = np.load(f) * rain
                    got[i] = [np.average(x[m], weights=cos[m]) for m in which.values()]
                    if keep is not None:
                        keep[i] = x[sea]
                cols.append(got)
                if keep is not None:
                    pts[n].append(keep)
            out.append(np.concatenate(cols, axis=1))
        return np.concatenate(out), {k: v[1] for k, v in pts.items()}

    def means(x):
        c, cl, cg, s, sl, sg, clt, olr = x.mean(0)
        return np.array([c + s, c / (c + s), clt, olr, s, c, cl + sl, cg + sg, sg, cg])

    data = {}
    for r in ("a15", "b15", "a7", "b7"):
        x, pts = series(r)
        data[r] = x
        dt = DT[r[1:]]
        print(f"\n{r}, new days")
        for k, p in (("conv", pts["precip_conv"]), ("all", pts["precip_conv"] + pts["precip_ls"])):
            e = events(p.astype(float), dt)
            print(f"  {k:5s}", "  ".join(f"{a} {v:.3g}" for a, v in e.items()))
    for title, first, judged in (("NEW DAYS 21-85 (judged)", DAYS - DROP, True), ("all days 6-85 (information)", 0, False)):
        def blocks(r, size):
            per = int(round(1440 / DT[r[1:]]))
            x = data[r][first * per:]
            return np.array([means(x[i:i + size * per]) for i in range(0, len(x) - size * per + 1, size * per)])

        def whole(r):
            return means(data[r][first * int(round(1440 / DT[r[1:]])):])

        base = (whole("a15") + whole("b15")) / 2
        pair = [whole("a7") - whole("a15"), whole("b7") - whole("b15")]
        dd = (pair[0] + pair[1]) / 2
        err = []
        for size in (5, 13):
            y = np.concatenate([blocks(a + "7", size) - blocks(a + "15", size) for a in "ab"])
            err.append(y.std(axis=0, ddof=1) / len(y) ** 0.5)
        e = np.maximum(*err)
        lim = [0.05 * base[0], 0.05, 0.01, 1.0]
        print(f"\n{title}: 7.5 against 15 min")
        for j, name in enumerate(rows):
            v = ""
            if j < 4:
                m = abs(dd[j])
                v = "YES" if m - 2 * e[j] > lim[j] else "no" if m + 2 * e[j] <= lim[j] else "undecided"
                v = f"limit {lim[j]:.3f}  {v if judged else '(' + v + ', no verdict)'}"
            print(f"  {name:24s} {base[j]:9.3f}  d {dd[j]:+8.3f} ± {2 * e[j]:.3f}  pairs {pair[0][j]:+.3f} {pair[1][j]:+.3f}"
                  f"  2e by 5 d / 13 d blocks {2 * err[0][j]:.3f} / {2 * err[1][j]:.3f}  {v}")


if __name__ == "__main__":
    a = [pathlib.Path(x) for x in sys.argv[2:]]
    {"cases": cases, "twin": twin, "read": read, "more": more, "long": long}[sys.argv[1]](*a)
