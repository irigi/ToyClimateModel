#!/usr/bin/env python3
"""Year-by-year comparison of two runs of the same aquaplanet case (question 29, step 1).

For each year boundary present in both runs' diagnostics.csv: the instantaneous global T_s
(`ts`), the annual-mean net TOA from the time integral `cum_toa_net` (J, global integral, divided
by the sphere area and the year), the annual-mean surface net from `cum_sfc_net`, and the
difference run − record. Where a run writes daily rows, the annual-mean T_s is given as well.

Usage: aqua_vs_record.py <record_run_dir> <run_dir> [--years N] [--out file.json]
No model run is made; both directories are only read.
"""

import argparse
import csv
import json
import math
from pathlib import Path

A_EARTH = 6.37122e6
AREA = 4.0 * math.pi * A_EARTH**2


def rows(run):
    with open(Path(run) / "diagnostics.csv") as f:
        return list(csv.DictReader(f))


def by_step(rs):
    return {int(r["step"]): r for r in rs}


def annual_mean_ts(rs, t0, t1):
    """Mean of `ts` over rows with t0 < time <= t1 (daily rows), or None if fewer than 300."""
    v = [float(r["ts"]) for r in rs if t0 < float(r["time_s"]) <= t1]
    return sum(v) / len(v) if len(v) >= 300 else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("record")
    ap.add_argument("run")
    ap.add_argument("--years", type=int, default=10)
    ap.add_argument("--out")
    a = ap.parse_args()
    rec, run = rows(a.record), rows(a.run)
    brec, brun = by_step(rec), by_step(run)
    # year boundaries: the steps of the run's rows that the record also has
    steps = [s for s in sorted(brun) if s in brec]
    out = []
    print(f"{'yr':>3} {'day':>8} | {'Ts rec':>8} {'Ts run':>8} {'d':>6} | "
          f"{'N rec':>6} {'N run':>6} {'d':>6} | {'Ssfc rec':>8} {'run':>6} | {'Ts ann rec':>10}")
    for i, s in enumerate(steps):
        rr, ru = brec[s], brun[s]
        t = float(ru["time_s"])
        yr = round(t / 86400 / 365.25, 3)
        if yr > a.years + 1e-6:
            break
        e = {"year": yr, "day": t / 86400, "step": s,
             "ts_record": float(rr["ts"]), "ts_run": float(ru["ts"])}
        if i > 0:
            sp = steps[i - 1]
            dt = t - float(brun[sp]["time_s"])
            for k, name in (("cum_toa_net", "toa"), ("cum_sfc_net", "sfc")):
                for lab, b in (("record", brec), ("run", brun)):
                    e[f"{name}_{lab}"] = (float(b[s][k]) - float(b[sp][k])) / AREA / dt
            e["ts_annual_record"] = annual_mean_ts(rec, float(brec[sp]["time_s"]), t)
        out.append(e)
        f = lambda k: f"{e[k]:8.2f}" if k in e and e[k] is not None else f"{'':>8}"
        g = lambda k: f"{e[k]:6.2f}" if k in e and e[k] is not None else f"{'':>6}"
        dts = e["ts_run"] - e["ts_record"]
        dn = e["toa_run"] - e["toa_record"] if "toa_run" in e else None
        print(f"{yr:3.0f} {e['day']:8.2f} | {f('ts_record')} {f('ts_run')} {dts:+6.2f} | "
              f"{g('toa_record')} {g('toa_run')} {('%+6.2f' % dn) if dn is not None else '':>6} | "
              f"{f('sfc_record')} {g('sfc_run')} | {f('ts_annual_record'):>10}")
    if a.out:
        Path(a.out).write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
