#!/usr/bin/env python3
"""Records for question 146: Köppen classes and the day-night range of the 2 m temperature with and without evaporation of falling
rain, from saved years. What is compared was fixed in docs/progress.md, entry "2026-12-23 (6)", before this ran. No rule, no verdict.

    python tools/rain_evap_climate.py        prints everything; writes out/rain_evap_climate/numbers.json and docs/figures/P7/rain_evap_koppen.png

The runs are only read (the scorecard itself would write its class map into them).
"""
import datetime as dt
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import water_budget as wb  # noqa: E402  first: it limits the threads
import numpy as np  # noqa: E402

import dtr_causes  # noqa: E402
import isd_stations  # noqa: E402
import koppen  # noqa: E402
import scorecard  # noqa: E402

Q, REF = wb.DATA / "out/q56", wb.DATA / "reference/derived/t42"
TEST, CTL, VIEW, GATE, CAND = wb.ROOT / "out/q142/years", wb.ROOT / "out/q141/year", Q / "gate_view", Q / "t42_gate_x81", Q / "t42_cand_x81"
NAMES = np.array([""] + [c for c, _ in koppen.CLASSES])


def classes(T, P):
    """Class numbers as the scorecard's (1 = Af); T [K], P [kg m-2 s-1], months first."""
    return koppen.classify_codes(np.asarray(T, float) - 273.15, np.asarray(P, float) * wb.MONTH) + 1


def compare(c, beck, w):
    """Numbers of one class map against the observed one; w: weight of each cell (area x land, 0 outside the P5 row's cells) [Mkm2]."""
    kind = lambda x, k: np.char.startswith(NAMES[x], k)  # noqa: E731
    a = lambda m: float((w * m).sum())  # noqa: E731
    bw, bs, obw, obs_ = kind(c, "BW"), kind(c, "BS"), kind(beck, "BW"), kind(beck, "BS")
    first = lambda x: np.array([n[:1] for n in NAMES])[x]  # noqa: E731
    return {"BW": a(bw), "BS": a(bs), "BW found": a(bw & obw) / a(obw), "BW right": a(bw & obw) / a(bw) if bw.any() else None, "BW wrong": a(bw & ~obw),
            "dry found": a((bw | bs) & (obw | obs_)) / a(obw | obs_), "main": a(first(c) == first(beck)) / a(w > 0), "all 30": a(c == beck) / a(w > 0)}


def every_step(run):
    """(T, P) of the first year of a run with monthly budgets: means over every step; only to check the sampling."""
    b, y = wb.Budget(run), {}
    n = b.h["diag"]
    kinds = [n.index(k) for k in ("precip_ls", "precip_conv", "precip_evap") if k in n]
    for m, _, get in b.each():
        y.setdefault(m, get("heat_diag"))
    return np.stack([y[m][n.index("tas")] for m in range(12)]), np.stack([y[m][kinds].sum(0) for m in range(12)])


def hourly_year(run, y):
    """(T, P): monthly means of model year y from the hourly maps, the same sampling for every single year."""
    t = np.concatenate([np.load(f) for f in sorted((run / "weather/time").glob("*.npy"))])
    month, out = np.floor((t - (y - 1) * wb.YEAR - 1) / wb.MONTH).astype(int), []
    for n in ("tas", "precip"):
        tot, count, at = np.zeros((12, 64, 128)), np.zeros(12), 0
        for x in wb.hourly(run, n):
            mo = month[at: at + len(x)]
            at += len(x)
            for k in range(12):
                z = np.asarray(x[mo == k], float)
                tot[k] += z.sum(0)
                count[k] += len(z)
        if count.min() < 700:
            raise SystemExit(f"{run}: year {y} is not whole in the hourly maps: {count}")
        out.append(tot / count[:, None, None])
    return tuple(out)


def day_night(run):
    """{station: means over the observed months of the daily maximum and minimum [degC], model and ISD}, as tools/dtr_causes.py."""
    isd = wb.ROOT / "out/isd"
    first = dt.datetime.fromisoformat(json.loads((isd / "isd.json").read_text())["hour0_utc"]).date()
    meta, info = json.loads((run / "meta.json").read_text()), json.loads((run / "stations/stations.json").read_text())
    names = [s["name"] for s in info["stations"]]
    t = np.load(run / "stations/time.npy").astype(float)
    sel = (t >= float(meta["config"]["climatology"]["start"])) & (t > 0)
    h, mo = t[sel] / 3600, np.minimum(((t[sel] / float(meta["calendar"]["year"])) % 1.0 * 12).astype(int), 11)
    tas, out = np.load(run / "stations/tas.npy")[sel].astype(float) - 273.15, {}
    for s in isd_stations.read_match():
        f = isd / f"{s['name']}.npz"
        if s["name"] not in names or not f.exists():
            continue
        o = np.load(f)["tas"].astype(float)
        d = dtr_causes.local_days(np.arange(o.size, dtype=float), s["lon"])
        u, back = np.unique(d, return_inverse=True)
        om = np.array([(first + dt.timedelta(days=int(x))).month - 1 for x in u])[back]
        x = dtr_causes.daily_maxmin(o, d, om)
        if x[0].size == 0:
            continue
        a = dtr_causes.monthly(*x)
        b = dtr_causes.monthly(*dtr_causes.daily_maxmin(tas[:, names.index(s["name"])], dtr_causes.local_days(h, s["lon"]), mo))
        good = ~np.isnan(a[:, 0]) & ~np.isnan(b[:, 0])
        if good.any():
            out[s["name"]] = {"lat": s["lat"], "lon": s["lon"], "model": b[good].mean(0).tolist(), "isd": a[good].mean(0).tolist()}
    return out


def figure(maps, land, lat, lon, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import ListedColormap
    cmap = ListedColormap([c for _, c in koppen.CLASSES])
    fig, axs = plt.subplots(len(maps), 2, figsize=(13, 3.4 * len(maps)), gridspec_kw={"width_ratios": [1.9, 1]}, constrained_layout=True)
    lo = np.where(lon > 180, lon - 360, lon)
    k = np.argsort(lo)
    for (ax, bx), (name, c) in zip(axs, maps.items()):
        x = np.where(land, c - 1.0, np.nan)[:, k]
        for a in (ax, bx):
            a.pcolormesh(lo[k], lat, x, cmap=cmap, vmin=-0.5, vmax=len(koppen.CLASSES) - 0.5, shading="nearest")
            a.set_facecolor("#f4f4f4")
            a.tick_params(labelsize=7)
        ax.set(ylim=(-58, 82), title=name + ": all classes")
        dry = np.where(land, np.where(np.char.startswith(NAMES[c], "BW"), 2, np.where(np.char.startswith(NAMES[c], "BS"), 1, 0)), np.nan)[:, k]
        bx.clear()
        bx.pcolormesh(lo[k], lat, dry, cmap=ListedColormap(["#dddddd", "#f5a500", "#c00000"]), vmin=-0.5, vmax=2.5, shading="nearest")
        for b in wb.BOXES:
            bx.add_patch(plt.Rectangle((b[3], b[1]), b[4] - b[3], b[2] - b[1], fill=False, ec="k", lw=0.8))
        bx.set(ylim=(-40, 55), xlim=(-130, 155), title="desert (red), steppe (orange)")
        bx.tick_params(labelsize=7)
    seen = sorted({int(v) for c in maps.values() for v in c[land]} - {0})
    fig.legend([plt.Rectangle((0, 0), 1, 1, color=koppen.CLASSES[v - 1][1]) for v in seen], [NAMES[v] for v in seen], loc="outside lower center", ncol=15, fontsize=8, frameon=False)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=110)
    print(path)


def main():
    lat, lon, w = wb.grid()
    land, beck = np.load(REF / "land.npy").astype(float), np.load(REF / "koppen_beck.npy").astype(int)
    area = w / w.sum() * 4 * np.pi * 6.371**2 * land  # million km2 of land
    p5 = (land >= 0.5) & (beck > 0)
    wa = area * p5
    clim = lambda r, n: np.load(r / f"climatology/monthly_{n}.npy").astype(float)  # noqa: E731
    pair = lambda r: (clim(r, "tas"), clim(r, "precip"))  # noqa: E731
    a, b = pair(CAND), pair(GATE)
    sets = {"test 8-9": pair(TEST), "x81 2-3": a, "x81 4-6": tuple((5 * q - 2 * p) / 3 for p, q in zip(a, b)), "x81 2-6": b,
            "test 8": hourly_year(TEST, 8), "test 9": hourly_year(TEST, 9), "control 7": hourly_year(CTL, 7), "view 7": hourly_year(VIEW, 7),
            "obs T and GPCP": (np.load(REF / "tas.npy").astype(float), np.load(REF / "pr.npy").astype(float) / 86400)}
    maps = {n: classes(*x) for n, x in sets.items()}
    out = {"koppen": {n: compare(c, beck, wa) for n, c in maps.items()} | {"Beck": compare(beck, beck, wa)}, "land_Mkm2": float(wa.sum())}
    print(f"1. KÖPPEN (several years: 6-hourly maps; single years: hourly maps), P5 cells: {p5.sum()} cells, {wa.sum():.1f} million km2 of land")
    f = lambda x: "  -  " if x is None else f"{x:5.3f}"  # noqa: E731
    print(f"{'':16} BW Mkm2 (share)  BS Mkm2 (share) | obs. BW found  model BW right  obs. dry found | main class  30 classes")
    for n, r in out["koppen"].items():
        print(f"{n:16} {r['BW']:6.1f} ({r['BW'] / wa.sum():.3f})  {r['BS']:6.1f} ({r['BS'] / wa.sum():.3f})  | {f(r['BW found'])}          {f(r['BW right'])}"
              f"           {f(r['dry found'])}          | {f(r['main'])}       {f(r['all 30'])}")
    print("BW where Beck has none [Mkm2]: " + ", ".join(f"{n} {r['BW wrong']:.2f}" for n, r in out["koppen"].items()))
    south, west = (lat < 12)[:, None], np.where(lon > 180, lon - 360, lon)[None]
    for lab, m in (("9-20N 20W-40E", ((lat > 9) & (lat < 20))[:, None] & (west > -20) & (west < 40)), ("South America", south & (west > -85) & (west < -30))):
        print(f"  of it {lab}: " + ", ".join(f"{n} {float((wa * m * np.char.startswith(NAMES[c], 'BW') * ~np.char.startswith(NAMES[beck], 'BW')).sum()):.2f}" for n, c in maps.items()))
    print("\ncheck: main and 30-class agreement of the scorecard's own loop (tools/koppen.py classify, cell by cell)")
    for n in ("test 8-9", "control 7", "view 7"):
        T, P = pair({"test 8-9": TEST, "control 7": CTL, "view 7": VIEW}[n])
        c = np.array([[koppen.CODE[koppen.classify(T[:, j, i] - 273.15, P[:, j, i] * wb.MONTH)] + 1 for i in range(128)] for j in range(64)])
        r = compare(c, beck, wa)
        print(f"  {n}: {r['main']:.4f} {r['all 30']:.4f} (6-hourly maps, as the scorecard)")
    e, six = classes(*every_step(CTL)), classes(*pair(CTL))
    print(f"  sampling, control 7, cells of {p5.sum()} that differ: every step - hourly {(e != maps['control 7'])[p5].sum()}, every step - 6-hourly {(e != six)[p5].sum()}")
    out["regions"] = {}
    print("\nREGIONS, share of land area BW / BS")
    order = list(maps) + ["Beck"]
    print(f"{'':16}" + "".join(f"{n:>16}" for n in order))
    for name, *bx in wb.BOXES:
        m = scorecard.in_box(lat, lon, (bx[0], bx[1], bx[2] % 360, bx[3] % 360)) & p5
        r = {n: [float((wa * m * np.char.startswith(NAMES[c], k)).sum() / wa[m].sum()) for k in ("BW", "BS")] for n, c in (maps | {"Beck": beck}).items()}
        out["regions"][name] = r | {"cells": int(m.sum())}
        print(f"{name + f' ({m.sum()})':16}" + "".join(f"{r[n][0]:>9.2f} /{r[n][1]:5.2f}" for n in order))

    print("\n2. DAY-NIGHT RANGE OF THE 2 m TEMPERATURE, model - ISD [K]")
    dn = {"test 8-9": day_night(TEST), "control 7": day_night(CTL), "view 7": day_night(VIEW)}
    common = [n for n in dn["view 7"] if all(n in d for d in dn.values())]
    dry = [n for n in common if NAMES[beck[abs(lat - dn["view 7"][n]["lat"]).argmin(), int(round((dn["view 7"][n]["lon"] % 360) / 2.8125)) % 128]].startswith("B")]
    out["day-night"] = {"stations": dn, "dry": dry}
    for lab, group in ((f"all {len(common)} stations", common), (f"{len(dry)} stations in cells of class B in Beck", dry)):
        for n, d in dn.items():
            x = np.array([[d[s]["model"], d[s]["isd"]] for s in group])  # station, model/isd, max/min
            r = x[:, 0, 0] - x[:, 0, 1] - (x[:, 1, 0] - x[:, 1, 1])
            q = {"range": float((x[:, 0, 0] - x[:, 0, 1]).mean()), "ISD": float((x[:, 1, 0] - x[:, 1, 1]).mean()), "difference": float(r.mean()),
                 "median": float(np.median(r)), "below": int((r < 0).sum()), "max": float((x[:, 0, 0] - x[:, 1, 0]).mean()), "min": float((x[:, 0, 1] - x[:, 1, 1]).mean())}
            out["day-night"].setdefault(lab, {})[n] = q
            print(f"  {lab}, {n}: range {q['range']:.2f} against {q['ISD']:.2f}: {q['difference']:+.2f} (median {q['median']:+.2f}), below ISD at {q['below']}; "
                  f"highest {q['max']:+.2f}, lowest {q['min']:+.2f}")
    print("  dry stations, range test | control | view | ISD: " + "; ".join(
        f"{s} " + " ".join(f"{dn[n][s]['model'][0] - dn[n][s]['model'][1]:.1f}" for n in dn) + f" {dn['view 7'][s]['isd'][0] - dn['view 7'][s]['isd'][1]:.1f}" for s in dry))
    d = np.array([[dn[n][s]["model"][0] - dn[n][s]["model"][1] for n in dn] for s in common])
    print(f"  station by station: test - control {np.mean(d[:, 0] - d[:, 1]):+.2f} (sd {np.std(d[:, 0] - d[:, 1], ddof=1):.2f}), test - view {np.mean(d[:, 0] - d[:, 2]):+.2f} "
          f"(sd {np.std(d[:, 0] - d[:, 2], ddof=1):.2f}), view - control {np.mean(d[:, 2] - d[:, 1]):+.2f} (sd {np.std(d[:, 2] - d[:, 1], ddof=1):.2f})")
    print("  P5 row (days in UTC), Sahara 10-22 K and open tropical ocean < 1.5 K:")
    for n, r in (("test 8-9", TEST), ("control 7", CTL), ("view 7", VIEW)):
        info = json.loads((r / "stations/stations.json").read_text())
        names, t, x = [s["name"] for s in info["stations"]], np.load(r / "stations/time.npy"), np.load(r / "stations/tas.npy")
        s = t >= json.loads((r / "climatology/sums.json").read_text())["start_s"]
        day, v = np.floor(t[s] / 86400).astype(int), {}
        for q in ("sahara", "tropical_pacific"):
            y = x[s, names.index(q)]
            v[q] = float(np.mean([np.ptp(y[day == k]) for k in np.unique(day) if (day == k).sum() >= 20]))
        out["day-night"].setdefault("P5", {})[n] = v
        print(f"    {n}: {v['sahara']:.2f}, {v['tropical_pacific']:.2f}")
    o = wb.ROOT / "out/rain_evap_climate"
    o.mkdir(parents=True, exist_ok=True)
    (o / "numbers.json").write_text(json.dumps(out, indent=1, default=float))
    figure({"With rain evaporation, mean of years 8-9": maps["test 8-9"], "Without, mean of years 2-3": maps["x81 2-3"],
            "Without, control, year 7 alone (compare with one year only)": maps["control 7"], "Observed (Beck et al. 2018)": beck}, p5, lat, lon,
           wb.ROOT / "docs/figures/P7/rain_evap_koppen.png")


if __name__ == "__main__":
    main()
