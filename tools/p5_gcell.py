#!/usr/bin/env python3
"""P5 step 1b (owner decision of 2026-12-03): the G cell (4.2°S 67.5°W) from hourly stations
on the cell (g_11) and its 8 neighbours.

    .venv/bin/python -I tools/p5_gcell.py LABEL=RUN_DIR [LABEL=RUN_DIR ...] [--months 1-10]
                                          [--png fig] [--json f]

For each run: the mean total, convective and large-scale precipitation at the cell and the
neighbour mean, over the months given (default January-October, the months both diagnosis
runs cover); per month; and whether the excess (cell minus neighbour mean, daily means) is
steady or comes in episodes: the share of the positive daily excess carried by the top 10 %
of days, and the fraction of days with the cell above its neighbours.
"""
import argparse
import json
import pathlib

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def load(d):
    s = d / "stations"
    names = [x["name"] for x in json.loads((s / "stations.json").read_text())["stations"]]
    t = np.load(s / "time.npy")
    f = {k: np.load(s / f"{k}.npy").astype(float) * 86400 for k in
         ("precip", "precip_conv", "precip_ls")}
    meta = json.loads((d / "meta.json").read_text())
    year = meta["calendar"]["year"]
    return names, t, f, year


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("runs", nargs="+")
    ap.add_argument("--months", default="1-10")
    ap.add_argument("--png")
    ap.add_argument("--json")
    a = ap.parse_args()
    m0, m1 = (int(x) for x in a.months.split("-"))
    out = {}
    for spec in a.runs:
        label, run = spec.split("=", 1)
        names, t, f, year = load(ROOT / run)
        c = names.index("g_11")
        nb = [i for i in range(len(names)) if i != c]
        # the value at time t is the rate over the hour ending at t
        tm = t - 1800.0
        month = np.minimum(((tm % year) / (year / 12)).astype(int), 11)
        day = np.floor(tm / 86400.0).astype(int)
        sel = (month >= m0 - 1) & (month <= m1 - 1)
        r = {"hours": int(sel.sum())}
        for k, v in f.items():
            r[k] = {"cell": float(v[sel, c].mean()), "nb": float(v[sel][:, nb].mean())}
        r["ratio"] = r["precip"]["cell"] / r["precip"]["nb"]
        r["ls_share_cell"] = r["precip_ls"]["cell"] / r["precip"]["cell"]
        r["ls_share_nb"] = r["precip_ls"]["nb"] / r["precip"]["nb"]
        r["monthly"] = {}
        for m in range(12):
            s = month == m
            if s.any():
                r["monthly"][MON[m]] = {k: [float(v[s, c].mean()), float(v[s][:, nb].mean())]
                                        for k, v in f.items()}
        # daily means over the selected months
        ds = np.unique(day[sel])
        P = f["precip"]
        cell_d = np.array([P[(day == x) & sel, c].mean() for x in ds])
        nb_d = np.array([P[(day == x) & sel][:, nb].mean() for x in ds])
        ex = cell_d - nb_d
        pos = np.sort(ex[ex > 0])[::-1]
        n10 = max(1, int(round(0.1 * len(ex))))
        r["days"] = len(ds)
        r["top10pct_days_share_of_positive_excess"] = float(pos[:n10].sum() / pos.sum())
        r["top10pct_days_share_of_net_excess"] = float(np.sort(ex)[::-1][:n10].sum() / ex.sum())
        r["frac_days_cell_above_nb"] = float((ex > 0).mean())
        r["daily_excess"] = ex.tolist()
        r["daily_doy"] = [float(((x * 86400.0) % year) / 86400.0) for x in ds]
        out[label] = r
        print(f"{label} ({run}), months {m0}-{m1}, {len(ds)} days:")
        for k in ("precip", "precip_conv", "precip_ls"):
            print(f"   {k:12s} cell {r[k]['cell']:6.2f}  nb {r[k]['nb']:6.2f} mm/day")
        print(f"   ratio {r['ratio']:.2f}; large-scale share cell {r['ls_share_cell']:.2f}, "
              f"nb {r['ls_share_nb']:.2f}")
        print(f"   top 10% of days carry {r['top10pct_days_share_of_positive_excess']:.2f} of the "
              f"positive excess ({r['top10pct_days_share_of_net_excess']:.2f} of the net); cell "
              f"above nb on {r['frac_days_cell_above_nb']:.2f} of days")
        print("   monthly P cell/nb (conv cell/nb, ls cell/nb):")
        for mn, v in r["monthly"].items():
            print(f"     {mn}: {v['precip'][0]:5.1f}/{v['precip'][1]:4.1f}  "
                  f"({v['precip_conv'][0]:4.1f}/{v['precip_conv'][1]:4.1f}, "
                  f"{v['precip_ls'][0]:4.1f}/{v['precip_ls'][1]:4.1f})")
    if a.png:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        n = len(out)
        fig, axs = plt.subplots(2, n, figsize=(6.5 * n, 8), squeeze=False)
        for col, (label, r) in enumerate(out.items()):
            ax = axs[0, col]
            ms = list(r["monthly"])
            x = np.arange(len(ms))
            w = 0.38
            cc = [r["monthly"][m]["precip_conv"][0] for m in ms]
            cl = [r["monthly"][m]["precip_ls"][0] for m in ms]
            nc = [r["monthly"][m]["precip_conv"][1] for m in ms]
            nl = [r["monthly"][m]["precip_ls"][1] for m in ms]
            ax.bar(x - w / 2, cc, w, color="tab:red", label="cell convective")
            ax.bar(x - w / 2, cl, w, bottom=cc, color="tab:blue", label="cell large-scale")
            ax.bar(x + w / 2, nc, w, color="salmon", label="neighbours convective")
            ax.bar(x + w / 2, nl, w, bottom=nc, color="lightblue", label="neighbours large-scale")
            ax.set_xticks(x)
            ax.set_xticklabels(ms)
            ax.set_ylabel("mm/day")
            ax.set_ylim(0, 22)
            ax.set_title(f"{label}: G cell vs neighbour mean, monthly")
            ax.legend(fontsize=7)
            ax = axs[1, col]
            ax.bar(r["daily_doy"], r["daily_excess"], width=1.0, color="k")
            ax.set_xlabel("day of year")
            ax.set_ylabel("cell − neighbour mean, daily [mm/day]")
            ax.set_ylim(-15, 50)
            ax.set_title(f"{label}: daily excess (top 10 % of days carry "
                         f"{100 * r['top10pct_days_share_of_positive_excess']:.0f} % of it)")
        fig.tight_layout()
        fig.savefig(ROOT / a.png, dpi=100)
    if a.json:
        for r in out.values():
            r.pop("daily_excess")
            r.pop("daily_doy")
        pathlib.Path(a.json).write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
