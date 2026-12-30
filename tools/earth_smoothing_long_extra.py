#!/usr/bin/env python3
"""Beside the reading of the long T42 test (docs/plans/earth-smoothing-t21.md, section 8): the tuning's targets, the whole ladder sheet, polar air.
Information only: no pass, no verdict. Every number is taken year by year; the two runs are compared by the scatter of their single years.

    P=/home/blue-whale/Projects/ToyClimateModel/.venv/bin/python
    $P tools/earth_smoothing_long_extra.py targets trial|read     E1 to E8, J, filters, E4n (tools/p5_score.py, tools/cloud_water_limit.py, unchanged)
    $P tools/earth_smoothing_long_extra.py sheet trial|read       every row of the ladder's sheet (needs the sheets that earth_smoothing_long.py makes)
    $P tools/earth_smoothing_long_extra.py polar trial|read       air of the high latitudes by season and level

trial: stage C, years 8 to 11, against its control (15 min, 2.4 h in both). read: 12 h against 2.4 h, years 9 to 13.
"""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
if sys.argv[1:2] == ["sheet"]:  # the sheet's observed values lie there
    sys.path.insert(0, str(ROOT.parent / "tcm-wt-maps/tools"))
import earth_smoothing_long as lo  # noqa: E402  first: it limits the threads
import numpy as np  # noqa: E402

T95 = {6: 2.447, 8: 2.306}  # two-sided, by degrees of freedom
T999 = {6: 5.959, 8: 5.041}


def years(what):
    if what == "trial":
        on, off, _ = lo.saved()
        return on, off, ("key on", "key off")
    if why := lo.planned(range(lo.FIRST, 14)):
        raise SystemExit("NOT READ: " + "; ".join(why))
    return *([lo.O / a / f"y{y}" for y in range(9, 14)] for a in ("12h", "2p4h")), ("12 h", "2.4 h")


def compare(x, y):
    """Means, change, its 95 % and 99.9 % width from the scatter of the single years (equal scatter in both runs)."""
    x, y = np.array(x, float), np.array(y, float)
    n = len(x) + len(y) - 2
    s = ((((x - x.mean()) ** 2).sum() + ((y - y.mean()) ** 2).sum()) / n * (1 / len(x) + 1 / len(y))) ** 0.5
    return x.mean(), y.mean(), x.mean() - y.mean(), T95[n] * s, T999[n] * s


def table(rows, a, b, names):
    """rows: (key, words, digits, observed or None, 'error' for a number whose best value is 0)."""
    print(f"| row | {names[0]} | {names[1]} | change | 95 % | word | observed |\n|---|---|---|---|---|---|---|")
    count = 0
    for k, w, n, obs in rows:
        p, q, d, w95, w999 = compare([v[k] for v in a], [v[k] for v in b])
        if abs(d) <= w95:
            word = "no change seen"
        else:
            count += 1
            word = "higher" if d > 0 else "lower"
            if obs is not None:
                word += ", better" if abs(p - obs) < abs(q - obs) else ", worse"
            word = f"**{word}**" + (" (99.9 %)" if abs(d) > w999 else "")
        print(f"| {w} | {p:.{n}f} | {q:.{n}f} | {d:+.{n}f} | {w95:.{n}f} | {word} | {'' if obs is None else f'{obs:.{n}f}'} |")
    print(f"{count} of {len(rows)} rows beyond 95 %; by chance alone about {0.05 * len(rows):.0f}")


def targets(what):
    import cloud_water_limit as cw
    import p5_score as ps
    data = lo.ROOT.parent / "ToyClimateModel"
    obs = ps.wp.obs(data / "reference/raw/cloud_cci")
    ps.wp.obs = lambda _: obs
    a, b, names = years(what)
    frozen, masks = cw.frozen()
    one = []
    for q in (a, b):
        one.append([])
        for p in q:
            save, np.save = np.save, lambda *a, **k: None  # the scorecard would write its class map into the run
            try:
                s = ps.score(p)
            finally:
                np.save = save
            m = json.loads((p / "meta.json").read_text())["config"]
            t1 = lo.health(p)["model_day"]
            d = cw.read(p, t1 - 365.25, t1, masks)
            verdict, rows, _ = cw.judge(frozen, *cw.values(d))
            clear = {r["region"]: r["s"] for r in rows if "s" in r}
            one[-1].append(s["E"] | {"J": s["J"], "failed": [k for k, ok in s["filters"].items() if not ok], "p5": s["p5_count"], "trop": s["trop_net_cre"], "band": s["band_error"],
                                     "low N": s["winter_low"][0], "low S": s["winter_low"][1], "rh N": s["rh_winter"][0], "rh S": s["rh_winter"][1],
                                     "had N": s["hadley"]["pos_1e10_kg_s"], "had S": abs(s["hadley"]["neg_1e10_kg_s"]), "map": s["map_corr"], "zonal": s["zonal_corr"], "e4n": max(clear.values()), "verdict": verdict} | clear)
            print(p.parent.name, p.name, "E " + " ".join(f"{x:.2f}" for x in s["E"].values()), f"J {s['J']:.2f}", "filters failed:", one[-1][-1]["failed"] or "none", flush=True)
            assert m["climatology"]["start"] == (t1 - 365.25) * 86400
    words = {"E1": "E1 cloud effect by band", "E2": "E2 tropics, net cloud effect", "E3": "E3 cover by band", "E4": "E4 liquid water, old comparison", "E5": "E5 winter low cloud", "E6": "E6 winter humidity over the sea",
             "E7": "E7 Hadley cells", "E8": "E8 rain by latitude", "J": "J, sum of squares"}
    print()
    table([(k, w, 2, 0.0) for k, w in words.items()] + [("trop", "net cloud effect 20S-20N, W m-2", 1, None), ("low N", "winter low cloud, sea 40-60N", 3, 0.497), ("low S", "the same, 40-60S", 3, 0.584),
          ("rh N", "winter humidity, sea 40-60N", 3, 0.802), ("rh S", "the same, 40-60S", 3, 0.819), ("had N", "Hadley cell, north, 1e10 kg/s", 2, 6.236), ("had S", "Hadley cell, south", 2, 8.158),
          ("map", "rain map, correlation", 3, 1.0), ("zonal", "rain by latitude, correlation", 3, 1.0)], *one, names)
    for n, q in zip(names, one):
        print(f"\n{n}: rows of P5 passed: {', '.join(str(v['p5']) for v in q)}\n  E4n, limit 1, by year; each run by itself, runs are not ranked (cloud-water-limit.md, section 8): " + "; ".join(f"{v['e4n']:.2f} {v['verdict']}" for v in q))
        print("  mean by region: " + "; ".join(f"{r} {np.mean([v[r] for v in q]):.2f}" for r in cw.REG))


def sheet(what):
    a, b, names = years(what)
    r = [[json.loads((lo.O / f"sheet/{p.parent.name}_{p.name}.json").read_text())["rows"] for p in q] for q in (a, b)]
    obs = lo.ls.observed()
    keys = [k for k in r[0][0] if not k.startswith(("observed", "number", "sea share", "ice north", "ice south"))]
    seen = lambda k: float(obs[k][0]) if k in obs else r[0][0].get(f"observed {k}")  # noqa: E731
    digits = lambda k: 3 if abs(r[1][0][k]) < 2 else 2 if abs(r[1][0][k]) < 30 else 1  # noqa: E731
    table([(k, k, digits(k), seen(k)) for k in keys], *r, names)


def at(x, ps, sig, level):
    """[month, level of the model, lat, lon] -> [month, lat, lon] on a pressure [Pa], linear in ln p."""
    lp, p = np.log(sig[None, :, None, None] * ps[:, None]), np.log(level)
    k = np.clip((lp < p).sum(1, keepdims=True), 1, len(sig) - 1)
    f = lambda z, q: np.take_along_axis(z, q, 1)[:, 0]  # noqa: E731
    w = (p - f(lp, k - 1)) / (f(lp, k) - f(lp, k - 1))
    return f(x, k - 1) * (1 - w) + f(x, k) * w


def polar(what):
    """Seasonal means on pressure levels, over the cells whose lowest level lies below that pressure in every month of every run; no reference beside it."""
    a, b, names = years(what)
    ls, sc = lo.ls, lo.ls.sc
    season = {"DJF": list(sc.DJF), "JJA": list(sc.JJA)}
    box = {"70-90N": ls.LAT >= 70, "70-90S": ls.LAT <= -70, "50-70N": (ls.LAT >= 50) & (ls.LAT < 70), "50-70S": (ls.LAT <= -50) & (ls.LAT > -70), "20S-20N": abs(ls.LAT) <= 20}
    get = lambda p, n: np.load(p / f"climatology/monthly_{n}.npy").astype(float)  # noqa: E731
    sig = np.array(json.loads((a[0] / "meta.json").read_text())["sigma"])
    ps = {p: get(p, "ps") for p in (*a, *b)}
    low = np.min([x.min(0) for x in ps.values()], 0) * sig[-1]
    out = []
    for q in (a, b):
        out.append([])
        for p in q:
            t, d = get(p, "t"), {}
            for n, x, good in [(f"{h} hPa", at(t, ps[p], sig, 100.0 * h), low > 100.0 * h) for h in (100, 250, 500, 850)] + [("2 m", get(p, "tas"), low > 0)]:
                for z, k in box.items():
                    m = k[:, None] & good
                    if (ls.W * m).sum() < 0.8 * (ls.W * k[:, None] * np.ones(m.shape)).sum():  # 850 hPa lies inside Antarctica
                        continue
                    d |= {f"{n}, {z}, {s}": ls.gm(x[ms], np.broadcast_to(m, x[ms].shape).astype(float)) for s, ms in season.items()}
            out[-1].append(d)
    table([(k, k, 2, None) for k in out[0][0]], *out, names)


if __name__ == "__main__":
    a = sys.argv[1:]
    f = {"targets": targets, "sheet": sheet, "polar": polar}.get(a[0] if a else "")
    f(a[1]) if f and a[1:] in (["trial"], ["read"]) else print(__doc__)
