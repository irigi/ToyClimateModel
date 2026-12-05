#!/usr/bin/env python3
"""P2 acceptance 6 (bistability): both branches hold at 1361 W m⁻².

    .venv/bin/python -I tools/p2_bistab.py WARM_RUN ICE_RUN [--json f]

For each run: the climatology window (last 5 years) mean sea-ice concentration (area mean and
the fraction of the ocean with concentration ≥ 0.15 or = 1), the ice edge (most equatorward
latitude where the zonal-mean concentration reaches 0.15) in each hemisphere, global-mean T_s,
and the T_s trend over the last 5 years from diagnostics.csv. The ice start must stay
ice-covered and the warm start must keep open water: two distinct climates.
"""
import argparse
import csv
import json
import pathlib

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent


def one(d):
    meta = json.loads((d / "meta.json").read_text())
    lat = np.degrees(np.asarray(meta["grid"]["lat"]))
    w = np.asarray(meta["grid"]["weights"])
    c = d / "climatology"
    sic = np.load(c / "mean_sic.npy").astype(float)
    ts = np.load(c / "mean_ts.npy").astype(float)
    nlat = len(lat)
    sic = sic.reshape(nlat, -1)
    ts = ts.reshape(nlat, -1)
    W = (w / w.sum())[:, None] * np.ones_like(sic) / sic.shape[1]
    zs = sic.mean(1)
    edge_n = [la for la, z in zip(lat, zs) if la > 0 and z >= 0.15]
    edge_s = [la for la, z in zip(lat, zs) if la < 0 and z >= 0.15]
    rows = list(csv.DictReader(open(d / "diagnostics.csv")))
    yr = meta["calendar"]["year"]
    t = np.array([float(r["time_s"]) for r in rows]) / yr
    tsd = np.array([float(r["ts"]) for r in rows])
    sel = t >= t.max() - 5
    trend = float(np.polyfit(t[sel], tsd[sel], 1)[0]) if sel.sum() > 2 else float("nan")
    yearly = [float(tsd[(t > y) & (t <= y + 1)].mean()) for y in range(int(t.max()))]
    return {"sic_area_mean": float((W * sic).sum()),
            "frac_ge_015": float((W * (sic >= 0.15)).sum()),
            "frac_eq_1": float((W * (sic >= 0.999)).sum()),
            "ice_edge_N": min(edge_n) if edge_n else None,
            "ice_edge_S": max(edge_s) if edge_s else None,
            "ts_mean": float((W * ts).sum()), "ts_trend_K_per_yr_last5": trend,
            "ts_yearly": yearly}


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("warm")
    ap.add_argument("ice")
    ap.add_argument("--json")
    a = ap.parse_args()
    out = {k: one(ROOT / v) for k, v in (("warm", a.warm), ("ice", a.ice))}
    for k, r in out.items():
        e = (f"{r['ice_edge_N']:.1f}°N / {r['ice_edge_S']:.1f}°S"
             if r["ice_edge_N"] is not None and r["ice_edge_S"] is not None else "none")
        print(f"{k}: sea ice area mean {r['sic_area_mean']:.3f}, ≥0.15 on {r['frac_ge_015']:.3f}, "
              f"=1 on {r['frac_eq_1']:.3f}; ice edge {e}; T_s {r['ts_mean']:.1f} K, trend "
              f"{r['ts_trend_K_per_yr_last5']:+.2f} K/yr; yearly T_s "
              + " ".join(f"{x:.1f}" for x in r["ts_yearly"]))
    two = out["ice"]["frac_eq_1"] > 0.99 and out["warm"]["frac_ge_015"] < 0.9
    print("both branches hold:", two)
    out["both_branches_hold"] = bool(two)
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
