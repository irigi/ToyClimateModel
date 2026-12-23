#!/usr/bin/env python3
"""Why does more of South Asia's summer rain fall on India when falling rain may evaporate? From saved years only; quantities, boxes
and readings were fixed in docs/progress.md, entry "2026-12-23 (2)", before this ran. Added after the first result, by the code review:
section j (the plan's range test against single years, which a1, b and d take from means of two and three years; onset with common thresholds).

    python tools/monsoon_shift.py            prints everything and writes out/monsoon_shift/numbers.json

With the key: years 8 and 9 (out/q142/years). Without: years 2-6 (out/q56/t42_gate_x81: 5-daily fields, multi-year maps), year 7 twice
(out/q56/gate_view and the control out/q141/year).
"""
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import water_budget as wb  # first: it limits the threads
import numpy as np

import dry_rain as dr

Q = wb.DATA / "out/q56"
TEST, CTL, VIEW, GATE, CAND = wb.ROOT / "out/q142/years", wb.ROOT / "out/q141/year", Q / "gate_view", Q / "t42_gate_x81", Q / "t42_cand_x81"
KEYS = [("test 8", TEST, 8), ("test 9", TEST, 9)]
OFF = [(f"year {y}", GATE, y) for y in range(2, 7)] + [("year 7 (view)", VIEW, 7), ("year 7 (control)", CTL, 7)]
HOURLY = KEYS + OFF[-2:]
YEAR_D = wb.YEAR / 86400
A = 6.371e6
BOX = {"India": (10, 25, 70, 90), "south": (0, 10, 60, 100), "east": (10, 25, 90, 112), "whole": (0, 30, 60, 112)}
OTHER = {"West Africa": ((5, 15, -15, 20), (6, 7, 8)), "northern Australia": ((-20, -10, 120, 150), (11, 0, 1)),
         "South America": ((-20, -5, -70, -40), (11, 0, 1)), "Central America": ((5, 20, -105, -75), (5, 6, 7, 8))}
JJA, AM, MAY = (5, 6, 7), (3, 4), (4,)
MON = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


def box(b, lat, lon):
    lo = np.where(lon > 180, lon - 360, lon) if b[2] < 0 else lon
    return ((lat >= b[0]) & (lat <= b[1]))[:, None] & ((lo >= b[2]) & (lo <= b[3]))[None]


def spread(off, n):
    """(mean, sd of one year) from values that are means of n years each: weighted, unbiased for equal single-year variance."""
    off, n = np.array(off, float), np.array(n, float)
    m = (off * n).sum() / n.sum()
    return m, float(np.sqrt((n * (off - m) ** 2).sum() / (len(off) - 1)))


def judge(test, off, n=None):
    """The rule of the entry for `clear`: both years outside the range and the difference beyond two standard errors."""
    n = n or [1] * len(off)
    m, sd = spread(off, n)
    d, se = np.mean(test) - m, sd * np.sqrt(1 / len(test) + 1 / sum(n))
    out = min(test) > max(off) or max(test) < min(off)
    return d, se, "clear" if out and abs(d) > 2 * se else "not separable"


def indication(test, off):
    out = min(test) > max(off) or max(test) < min(off)
    big = max(np.ptp(test), np.ptp(off))
    return "indication" if out and abs(np.mean(test) - np.mean(off)) > 3 * big else "not separable"


def inflow(fx, fy, m, lat):
    """Flow [kg/s] into the box m across its four edges; fx, fy [kg/m/s] at cell centres, averaged across the edge."""
    j, i = np.where(m.any(1))[0], np.where(m.any(0))[0]
    dlat, dlon = np.radians(abs(np.gradient(lat))), 2 * np.pi / m.shape[1]
    ew = lambda k, s: s * (0.5 * (fx[j, k] + fx[j, (k - s) % m.shape[1]]) * A * dlat[j]).sum()  # noqa: E731
    ns = lambda k, o, s: s * (0.5 * (fy[k, i] + fy[o, i]) * A * np.cos(np.radians(0.5 * (lat[k] + lat[o]))) * dlon).sum()  # noqa: E731
    return {"west": ew(i[0], 1), "east": ew(i[-1], -1), "south": ns(j[-1], j[-1] + 1, 1), "north": ns(j[0], j[0] - 1, -1)}


def groups(wet):
    """Sizes of the 8-connected areas of a small mask, and the size of its own area for every True cell."""
    size, seen = np.zeros(wet.shape, int), np.zeros(wet.shape, bool)
    sizes = []
    for c in zip(*np.where(wet)):
        if seen[c]:
            continue
        todo, area = [c], []
        seen[c] = True
        while todo:
            a = todo.pop()
            area.append(a)
            for dj in (-1, 0, 1):
                for di in (-1, 0, 1):
                    b = (a[0] + dj, a[1] + di)
                    if 0 <= b[0] < wet.shape[0] and 0 <= b[1] < wet.shape[1] and wet[b] and not seen[b]:
                        seen[b] = True
                        todo.append(b)
        sizes.append(len(area))
        for a in area:
            size[a] = len(area)
    return sizes, size


def divergence(u, v, lat):
    c = np.cos(np.radians(lat))[:, None]
    dx, y = np.radians(360 / u.shape[-1]), np.radians(lat)
    return (np.roll(u, -1, -1) - np.roll(u, 1, -1)) / (2 * dx * A * c) + np.gradient(v * c, y, axis=-2) / (A * c)


def month_of(day):
    """Calendar month of the model (twelve equal ones) of a day in the year."""
    return np.minimum((np.asarray(day) / YEAR_D * 12).astype(int), 11)


class Year:
    """One model year of a run: 5-daily fields, and hourly fields as days where saved."""

    def __init__(self, run, y):
        meta = json.loads((run / "meta.json").read_text())["config"]
        self.run, self.y, self.dt = run, y, meta["dt"]
        sh = np.array(meta["sigma_half"])
        self.sig, self.ds = 0.5 * (sh[1:] + sh[:-1]), np.diff(sh)
        st = [int(f.stem.split("_")[1]) for f in sorted((run / "fields").glob("q_[0-9]*.npy"))]
        self.steps = [s for s in st if (y - 1) * wb.YEAR < s * self.dt <= y * wb.YEAR]
        self.month = month_of([(s * self.dt - (y - 1) * wb.YEAR - 1) / 86400 for s in self.steps])

    def snap(self, n, months):
        for s, m in zip(self.steps, self.month):
            if m in months:
                yield np.load(self.run / f"fields/{n}_{s:06d}.npy").astype(float)

    def time(self):
        return np.concatenate([np.load(f) for f in sorted((self.run / "weather/time").glob("*.npy"))])

    def days(self, n):
        """(day in the year, daily means) of an hourly field."""
        t, first = self.time(), (self.y - 1) * wb.YEAR
        k = np.where((t > first) & (t <= self.y * wb.YEAR + 1))[0]
        a, off = [], 0
        for x in wb.hourly(self.run, n):
            lo, hi = max(k[0] - off, 0), min(k[-1] + 1 - off, len(x))
            if hi > lo:
                a.append(np.asarray(x[lo:hi]))
            off += len(x)
        a = np.concatenate(a)
        d = len(a) // 24
        return np.arange(d) + 0.5, a[: d * 24].reshape(d, 24, *a.shape[1:]).mean(1)


def fluxes(yr, months, m, lat):
    """Import across the edges [mm/day over the box] of the whole column, mean part and rest; means of wind x layer mass and q."""
    t = yr.time()
    names = ("uas", "u850", "u250", "vas", "v850", "v250")
    st = [s for s, k in zip(yr.steps, yr.month) if k in months]
    ih = [int(abs(t - s * yr.dt).argmin()) for s in st]
    h = {n: np.concatenate([np.asarray(x) for x in wb.hourly(yr.run, n)])[ih].astype(float) for n in names}
    tot, U, V, Qm, vs, n = 0.0, 0.0, 0.0, 0.0, 0.0, len(st)
    for i, s in enumerate(st):
        q, v, ps = (np.load(yr.run / f"fields/{f}_{s:06d}.npy").astype(float) for f in ("q", "v", "ps"))
        q, p, dp = np.clip(q, 0, None), yr.sig[:, None, None] * ps, yr.ds[:, None, None] * ps / wb.G
        zp = np.stack([np.full_like(ps, 25000.0), np.full_like(ps, 85000.0), np.maximum(ps, 85100.0)])
        u = dr.fit_levels(p, zp, np.stack([h["u250"][i], h["u850"][i], h["uas"][i]]))
        tot = tot + np.stack([(q * u * dp).sum(0), (q * v * dp).sum(0)]) / n
        vs = vs + (q * dr.fit_levels(p, zp, np.stack([h["v250"][i], h["v850"][i], h["vas"][i]])) * dp).sum(0) / n
        U, V, Qm = U + u * dp / n, V + v * dp / n, Qm + q / n
    return tot, U, V, Qm, vs


def seasonal(p, months, m, w):
    return float((p[list(months)].mean(0) * w)[m].sum() / w[m].sum())


def main():
    lat, lon, w = wb.grid()
    land = np.load(wb.DATA / "reference/derived/t42/land.npy") > 0.5
    obs = np.load(wb.DATA / "reference/derived/t42/pr.npy").astype(float)
    m = {n: box(b, lat, lon) for n, b in BOX.items()}
    ind = m["India"]
    area = w[ind].sum() * 2 * np.pi * A**2 / 128
    mean = lambda f, k: float((f * w)[k].sum() / w[k].sum())  # noqa: E731
    clim = lambda r, n: np.load(r / f"climatology/monthly_{n}.npy").astype(float)  # noqa: E731
    out = {}

    # single years of the runs with budgets, every step
    B = {}
    for name, run, i in (("test 8", TEST, 0), ("test 9", TEST, 1), ("control", CTL, 0)):
        b = wb.Budget(run)
        d = {}
        for k, (mo, sec, get) in enumerate(b.each()):
            if k // 12 == i:
                d[mo] = (sec, get("vapour_terms"), get("heat_diag"), get("heat_terms"), get("vapour_storage"))
        B[name] = (b, d)

    def budget(name, months, what):
        b, d = B[name]
        names = b.h["diag"]
        x = [d[k][2][names.index(what)] * 86400 if what in names else 0 * w for k in months]
        return np.mean(x, 0)

    def multi(run, n, scale):  # years 2-3 and 4-6 from the two climatologies of one run
        a, c = clim(CAND, n) * scale, clim(GATE, n) * scale
        return a, (5 * c - 2 * a) / 3

    # rain and evaporation of every group without the key: (monthly maps, years in it)
    rain = dict(zip(("2-3", "4-6"), multi(GATE, "precip", 86400))) | {"7v": clim(VIEW, "precip") * 86400, "7c": clim(CTL, "precip") * 86400}
    evap = dict(zip(("2-3", "4-6"), multi(GATE, "evap", 86400))) | {"7v": clim(VIEW, "evap") * 86400, "7c": clim(CTL, "evap") * 86400}
    conv = dict(zip(("2-3", "4-6"), multi(GATE, "precip_conv", 86400))) | {"7v": clim(VIEW, "precip_conv") * 86400, "7c": clim(CTL, "precip_conv") * 86400}
    N = [2, 3, 1, 1]
    trd = {}
    for t in ("test 8", "test 9"):
        trd[t] = {n: np.stack([budget(t, (k,), n) for k in range(12)]) for n in ("precip_ls", "precip_conv", "precip_evap", "evap")}
        trd[t]["P"] = trd[t]["precip_ls"] + trd[t]["precip_conv"] + trd[t]["precip_evap"]

    def line(label, test, off, n=N, extra=""):
        d, se, v = judge(test, off, n)
        print(f"  {label}: test {test[0]:.2f} {test[1]:.2f} | without the key " + " ".join(f"{x:.2f}" for x in off) + f" | {d:+.2f} +- {se:.2f} {v}{extra}")
        return {"test": test, "off": off, "difference": d, "se": se, "reading": v}

    print("a1. RAIN, EVAPORATION AT THE GROUND, IMPORT, June-August [mm/day]; without the key: years 2-3, 4-6, 7 view, 7 control")
    out["a1"] = {}
    for n, k in m.items():
        for q, tr, of in (("rain", [trd[t]["P"] for t in trd], rain), ("evaporation", [trd[t]["evap"] for t in trd], evap)):
            out["a1"][f"{n} {q}"] = line(f"{n} {q}", [seasonal(x, JJA, k, w) for x in tr], [seasonal(x, JJA, k, w) for x in of.values()])
        out["a1"][f"{n} import"] = line(f"{n} rain - evaporation", [seasonal(x["P"] - x["evap"], JJA, k, w) for x in trd.values()],
                                        [seasonal(rain[q] - evap[q], JJA, k, w) for q in rain])
    print("  from the vapour terms of every step (transport, all layers), India:")
    exact = {}
    for name, (b, d) in B.items():
        i = b.v["terms"].index("sl_advection")
        ps = clim(TEST if "test" in name else CTL, "ps")
        x = np.mean([(d[k][1][i] * np.diff(b.v["sigma_half"])[:, None, None] * ps[k] / wb.G).sum(0) * 86400 for k in JJA], 0)
        exact[name] = mean(x, ind)
        print(f"    {name}: {exact[name]:.2f}")

    print("\na2. IMPORT ACROSS THE EDGES OF THE INDIA BOX, June-August [mm/day over the box], 5-daily, zonal wind rebuilt from three levels")
    F = {}
    for name, run, y in HOURLY:
        yr = Year(run, y)
        tot, U, V, Qm, vs = fluxes(yr, JJA, ind, lat)
        c = 86400 / area
        e = {k: x * c for k, x in inflow(*tot, ind, lat).items()}
        chk = {k: x * c for k, x in inflow(tot[0], vs, ind, lat).items()}
        F[name] = {"edges": e, "sum": sum(e.values()), "U": U, "V": V, "Q": Qm}
        ref = exact.get(name) or exact.get("control" if name == "year 7 (control)" else "", None)
        print(f"  {name}: " + ", ".join(f"{k} {x:+.2f}" for k, x in e.items()) + f" | sum {sum(e.values()):+.2f}"
              + (f", exact {ref:+.2f} ({sum(e.values()) / ref - 1:+.0%})" if ref else "")
              + f" | north and south edge with v rebuilt the same way {chk['north']:+.2f} {chk['south']:+.2f}")
        F[name]["exact"] = ref
    on, of = [F[k[0]] for k in KEYS], [F[k[0]] for k in OFF[-2:]]
    av = lambda g, k: np.mean([x[k] for x in g], 0)  # noqa: E731
    U1, U0, V1, V0, Q1, Q0 = av(on, "U"), av(of, "U"), av(on, "V"), av(of, "V"), av(on, "Q"), av(of, "Q")
    part = {"wind x old moisture": ((U1 - U0) * Q0, (V1 - V0) * Q0), "old wind x moisture": (U0 * (Q1 - Q0), V0 * (Q1 - Q0)),
            "both": ((U1 - U0) * (Q1 - Q0), (V1 - V0) * (Q1 - Q0))}
    out["a2"] = {k: {"edges": F[k]["edges"], "sum": F[k]["sum"], "exact": F[k]["exact"]} for k in F}
    out["split"] = {}
    print("  change of the mean flow's import (test less the two year-7 runs), whole column:")
    for k, (a, b) in part.items():
        e = {n: x * 86400 / area for n, x in inflow(a.sum(0), b.sum(0), ind, lat).items()}
        out["split"][k] = e
        print(f"    {k}: " + ", ".join(f"{n} {x:+.2f}" for n, x in e.items()) + f" | sum {sum(e.values()):+.2f}")
    d = np.mean([x["sum"] for x in on]) - np.mean([x["sum"] for x in of])
    s = sum(sum(e.values()) for e in out["split"].values())
    print(f"    eddies (rest): {d - s:+.2f}; total {d:+.2f}; reading of the sums: {indication([x['sum'] for x in on], [x['sum'] for x in of])}")
    print("  the same at 850 hPa only [mm/day per 100 hPa], monthly winds and 5-daily moisture:")
    g8 = {}
    for name, run, y in HOURLY:
        yr = Year(run, y)
        dd, u = yr.days("u850")
        v = yr.days("v850")[1]
        sel = np.isin(month_of(dd), JJA)
        q8 = np.mean([dr.fit_levels(np.full((1, 64, 128), 85000.0), yr.sig[:, None, None] * ps, q)[0]
                      for q, ps in zip(yr.snap("q", JJA), yr.snap("ps", JJA))], 0)
        g8[name] = (u[sel].mean(0).astype(float), v[sel].mean(0).astype(float), q8)
    a1, a0 = ([np.mean([g8[k[0]][i] for k in g], 0) for i in range(3)] for g in (KEYS, OFF[-2:]))
    k8 = 86400 / area * 1e4 / wb.G
    out["850"] = {}
    for k, (a, b) in {"without the key": (a0[0] * a0[2], a0[1] * a0[2]), "wind x old moisture": ((a1[0] - a0[0]) * a0[2], (a1[1] - a0[1]) * a0[2]),
                      "old wind x moisture": (a0[0] * (a1[2] - a0[2]), a0[1] * (a1[2] - a0[2]))}.items():
        e = {n: x * k8 for n, x in inflow(a, b, ind, lat).items()}
        out["850"][k] = e
        print(f"    {k}: " + ", ".join(f"{n} {x:+.2f}" for n, x in e.items()) + f" | sum {sum(e.values()):+.2f}")

    print("\nb. OTHER SUMMER MONSOONS, own season [mm/day]; without the key: years 2-3, 4-6, 7 view, 7 control")
    out["b"] = {}
    for n, (b, mo) in ({"India": (BOX["India"], JJA)} | OTHER).items():
        k = box(b, lat, lon)
        out["b"][n] = line(f"{n} ({'-'.join((MON[mo[0]], MON[mo[-1]]))}, {k.sum()} cells)", [seasonal(x["P"], mo, k, w) for x in trd.values()],
                           [seasonal(x, mo, k, w) for x in rain.values()], extra=f" | GPCP {seasonal(obs, mo, k, w):.2f}")

    print("\nc. DAILY RAIN PER CELL, India box, June-August")
    out["c"] = {}
    jj, ii = np.where(ind.any(1))[0], np.where(ind.any(0))[0]
    sub = np.ix_(jj, ii)
    gp = dr.gpcp_daily(lat, lon)
    gm = np.array([(np.datetime64("2015-01-01") + np.timedelta64(k, "D")).astype("datetime64[M]").astype(int) % 12 for k in range(len(gp))])
    series = {n: Year(r, y).days("precip") for n, r, y in HOURLY}
    for n in list(series) + ["GPCP daily"]:
        x = gp[np.isin(gm, JJA)] if n == "GPCP daily" else series[n][1][np.isin(month_of(series[n][0]), JJA)] * 86400
        x = x[(slice(None),) + sub]
        ww = np.broadcast_to(w[sub], x.shape)
        hv = x > 50
        sz = np.stack([groups(d)[1] for d in hv])
        r = {"share of rain from days > 50": (x * ww)[hv].sum() / (x * ww).sum(), "cell-days > 50": (hv * ww).sum() / ww.sum(),
             "rain on the other days [mm/day]": (x * ww * ~hv).sum() / ww.sum(), "share of the rain on heavy cells: areas of 1-2": (x * ww)[hv & (sz <= 2)].sum() / max((x * ww)[hv].sum(), 1e-9),
             "areas of 6 and more": (x * ww)[sz >= 6].sum() / max((x * ww)[hv].sum(), 1e-9), "largest day [mm]": x.max(),
             "rain [mm/day]": (x * ww).sum() / ww.sum()}
        out["c"][n] = {k: float(v) for k, v in r.items()}
        print(f"  {n}: " + ", ".join(f"{k} {v:.2f}" for k, v in r.items()))
    print("  ascent on cells with > 50 mm/day: omega at 500 hPa at the 5-daily times [Pa/s], divergence 250 less 850 hPa of the day [1e-5/s]")
    for n, r, y in HOURLY:
        yr = Year(r, y)
        dd, p = series[n]
        dv = divergence(yr.days("u250")[1], yr.days("v250")[1], lat) - divergence(yr.days("u850")[1], yr.days("v850")[1], lat)
        sel = np.isin(month_of(dd), JJA)
        pb, db = (p[sel] * 86400)[(slice(None),) + sub], dv[sel][(slice(None),) + sub] * 1e5
        hv = pb > 50
        sz = np.stack([groups(d)[1] for d in hv])
        om, sm = [], []
        for s, k in zip(yr.steps, yr.month):
            if k in JJA:
                o, ps = (np.load(r / f"fields/{f}_{s:06d}.npy").astype(float) for f in ("omega", "ps"))
                day = min(int((s * yr.dt - (y - 1) * wb.YEAR - 1) / 86400), len(p) - 1)
                h = p[day][sub] * 86400 > 50
                om += list(dr.fit_levels(np.full((1, 64, 128), 50000.0), yr.sig[:, None, None] * ps, o)[0][sub][h])
                sm += list(groups(h)[1][h])
        om, sm = np.array(om), np.array(sm)
        f = lambda x: f"{np.mean(x):+.2f} ({len(x)})" if len(x) else "none"  # noqa: E731
        print(f"    {n}: omega all {f(om)}, 1-2 cells {f(om[sm <= 2])}, 6+ {f(om[sm >= 6])}; divergence all {f(db[hv])}, 1-2 cells {f(db[hv & (sz <= 2)])}, 6+ {f(db[sz >= 6])}")
        out["c"][n]["omega500 heavy"] = float(om.mean()) if len(om) else None
        out["c"][n]["divergence heavy"] = float(db[hv].mean())

    print("\nd, e. MONTH BY MONTH, India box: rain [mm/day] and convective share of what forms")
    out["d"] = {}
    rows = {t: (x["P"], x["precip_conv"] / 1, x["precip_ls"]) for t, x in trd.items()} | {k: (rain[k], conv[k], rain[k] - conv[k]) for k in rain}
    for t, (a, c, l) in rows.items():
        pm = [mean(a[k], ind) for k in range(12)]
        cs = [mean(c[k], ind) / (mean(c[k], ind) + mean(l[k], ind)) for k in range(12)]
        out["d"][t] = {"rain": pm, "convective share": cs}
        print(f"  {t}: " + " ".join(f"{MON[k]} {pm[k]:.1f}/{cs[k]:.2f}" for k in range(3, 11)))
    print("  GPCP: " + " ".join(f"{MON[k]} {mean(obs[k], ind):.1f}" for k in range(3, 11)))
    for k in range(3, 9):
        line(f"  rain {MON[k]}", [out["d"][t]["rain"][k] for t in trd], [out["d"][t]["rain"][k] for t in rain])
    print("  onset (first of 10 days whose two 5-day means both exceed half of the run's own June-August mean), day of year:")
    out["e"] = {}
    for n, (dd, p) in series.items():
        x = (p * 86400 * w)[:, ind].sum(1) / w[ind].sum()
        half = 0.5 * x[np.isin(month_of(dd), JJA)].mean()
        r5 = np.convolve(x, np.ones(5) / 5, "valid")
        on_ = next((k for k in range(90, 270) if r5[k] > half and r5[k + 5] > half), None)
        out["e"][n] = on_
        print(f"    {n}: {on_} (threshold {half:.1f} mm/day)")

    print("\nf. HEATING, June-August [K/day], layers of the budget; test 8, test 9 (control)")
    out["f"] = {}
    HG = {"large-scale condensation": ["large_scale_condensation", "precipitation_fall"], "convection": ["simplified_betts_miller", "dry_adjustment"],
          "evaporation of rain": ["rain_evaporation"]}
    lay = wb.layer_index(np.array(B["control"][0].h["sigma_half"]))
    for n in ("India", "south"):
        for g, terms in HG.items():
            r = {}
            for t, (b, d) in B.items():
                ds = np.diff(b.h["sigma_half"])
                x = np.mean([sum(d[k][3][i] for i, q in enumerate(b.h["terms"]) if q in terms) * np.ones((26, 1, 1)) for k in JJA], 0) * 86400
                r[t] = {L: mean(np.tensordot(ds[lay[L]], np.broadcast_to(x, (26, 64, 128))[lay[L]], 1) / ds[lay[L]].sum(), m[n]) for L in ("upper", "middle", "lower", "boundary layer")}
            out["f"][f"{n} {g}"] = r
            print(f"  {n}, {g}: " + "; ".join(f"{L} {r['test 8'][L]:+.2f} {r['test 9'][L]:+.2f} ({r['control'][L]:+.2f})" for L in r["control"]))

    print("\ng, h, i. BEFORE AND DURING THE SEASON; without the key: years 2, 3, 4, 5, 6, 7 view, 7 control (5-daily fields)")
    north, sea = box((20, 35, 60, 100), lat, lon) & land, box((-10, 5, 60, 100), lat, lon) & ~land
    dry = box((10, 35, 60, 90), lat, lon) & land
    lev = np.broadcast_to(np.array([200, 250, 300, 400, 500.0])[:, None, None] * 100, (5, 64, 128))
    S = {}
    for n, r, y in KEYS + OFF:
        yr = Year(r, y)
        for per, mo in (("April", (3,)), ("April-May", AM), ("May", MAY), ("June-August", JJA)):
            T = np.mean([dr.fit_levels(lev, yr.sig[:, None, None] * ps, t).mean(0) for t, ps in zip(yr.snap("t", mo), yr.snap("ps", mo))], 0)
            pw = np.mean([(q * yr.ds[:, None, None] * ps / wb.G).sum(0) for q, ps in zip(yr.snap("q", mo), yr.snap("ps", mo))], 0)
            tas, sm, pr = (np.mean(list(yr.snap(f, mo)), 0) for f in ("tas", "mrso", "precip"))
            for lab, v in (("T 200-500 hPa land [K]", mean(T, north)), ("T 200-500 hPa land - sea [K]", mean(T, north) - mean(T, sea)),
                           ("soil moisture [kg/m2]", mean(sm, dry)), ("near-surface T land [K]", mean(tas, dry)),
                           ("column water India [kg/m2]", mean(pw, ind)), ("rain India, 5-daily [mm/day]", mean(pr, ind) * 86400)):
                S.setdefault((per, lab), []).append(v)
    out["g-h"] = {}
    for (per, lab), v in sorted(S.items(), key=lambda x: x[0][1]):
        out["g-h"][f"{lab} {per}"] = line(f"{lab}, {per}", v[:2], v[2:], [1] * 7)
    print("  winds at 850 hPa [m/s], hourly; without the key: year 7 view, 7 control")
    ar, eq = box((5, 20, 50, 70), lat, lon), box((-5, 5, 40, 55), lat, lon)
    W = {}
    for n, r, y in HOURLY:
        dd, u = Year(r, y).days("u850")
        v = Year(r, y).days("v850")[1]
        for k in range(3, 9):
            s = month_of(dd) == k
            W.setdefault(("eastward, Arabian Sea", k), []).append(mean(u[s].mean(0), ar))
            W.setdefault(("northward, equator off Africa", k), []).append(mean(v[s].mean(0), eq))
    out["i"] = {}
    for (lab, k), v in sorted(W.items()):
        v = [float(x) for x in v]
        out["i"][f"{lab} {MON[k]}"] = {"test": v[:2], "off": v[2:], "reading": indication(v[:2], v[2:])}
        print(f"    {lab}, {MON[k]}: test {v[0]:+.2f} {v[1]:+.2f} | {v[2]:+.2f} {v[3]:+.2f} | {indication(v[:2], v[2:])}")
    print("\nj. ADDED AFTER THE FIRST RESULT. Rain against SINGLE years, 5-daily fields for every year alike; without the key: years 2-6, 7 view, 7 control")
    out["j"] = {}
    sets = [(f"{n}, Jun-Aug", m[n], JJA) for n in BOX] + [(f"India, {MON[k]}", ind, (k,)) for k in range(3, 9)]
    sets += [(n, box(b, lat, lon), mo) for n, (b, mo) in OTHER.items()]
    snaps = {n: (yr.month, np.stack([np.load(yr.run / f"fields/precip_{s:06d}.npy") for s in yr.steps]) * 86400.0) for n, yr in ((n, Year(r, y)) for n, r, y in KEYS + OFF)}
    for n, k, mo in sets:
        v = [mean(p[np.isin(q, mo)].mean(0), k) for q, p in snaps.values()]
        out["j"][n] = line(n, v[:2], v[2:], [1] * 7)
    print("  onset with one threshold for all runs, day of year: " + ", ".join(series))
    out["onset common"] = {}
    for th in (5.0, 6.5, 8.0, 10.0, 12.0):
        r = []
        for dd, p in series.values():
            r5 = np.convolve((p * 86400 * w)[:, ind].sum(1) / w[ind].sum(), np.ones(5) / 5, "valid")
            r.append(next((k for k in range(90, 270) if r5[k] > th and r5[k + 5] > th), None))
        out["onset common"][str(th)] = r
        print(f"    {th:.1f} mm/day: {r}")
    o = wb.ROOT / "out/monsoon_shift"
    o.mkdir(parents=True, exist_ok=True)
    (o / "numbers.json").write_text(json.dumps(out, indent=1, default=float))


if __name__ == "__main__":
    main()
