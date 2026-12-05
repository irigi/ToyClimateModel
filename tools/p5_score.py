#!/usr/bin/env python3
"""Score of the joint P5 sweep (owner decision on the P5 sweep proposal, 2026-12-01).

    .venv/bin/python -I tools/p5_score.py NAME=out/<run> [...] --base NAME [--json f] [--md f]

Per run (year-2 climatology at T21, or the run's climatology window): the hard filters, the
errors E1–E8 and J = Σ E², the P5 rows (tools/p5_rows.py; at T21 the cost row is not counted),
and the P5 rows that pass in the base run but fail in this one ("lost").

Definitions, fixed before any sweep run (docs/progress.md, entry 2026-12-01 evening, as accepted
by the owner):
- Hard filters: P4 criteria 1–2 (albedo 0.27–0.33, OLR 228–250, net TOA ±8, SW CRE −30 to −60,
  LW CRE +15 to +35); cover ≥ 0.51; energy closure ≤ 0.5 W m⁻²; global P 2.4–3.4 mm/day; the
  annual precipitation **map** correlation against GPCP ≥ 0.694 (the quantity the earlier bars
  were set on: s1 0.704 − 0.01; the proposal's text said "zonal", which was a slip).
- E1 CERES CRE band error (tools/cre_bands.py, 7 bands, SW and LW, area-weighted RMS) / 5 W m⁻².
- E2 |20°S–20°N net CRE − CERES| / 10 W m⁻².
- E3 area-weighted RMS of the band cover against CERES over the same 7 bands / 0.08.
- E4 RMS of ln(LWP / Cloud_cci) over 10°S–10°N, 15–35°N, 15–35°S, 45–65°S and global / ln 2.
- E5 mean |winter low cover − GOCCP| over the 40–60°N DJF and 40–60°S JJA oceans
  (GOCCP 0.497, 0.584) / 0.10.
- E6 mean |winter near-surface ocean RH − ICOADS| over 40–60°N DJF and 40–60°S JJA
  (ICOADS 0.802, 0.819) / 0.05.
- E7 mean relative error of the annual Hadley cells at σ 0.7 against NCEP/NCAR
  (6.24, 8.16 × 10¹⁰ kg s⁻¹) / 0.25.
- E8 max(0, 0.85 − zonal precipitation correlation) / 0.10.
"""
import argparse
import contextlib
import io
import json
import math
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import p5_rows  # noqa: E402
import q13_cap_report as rep  # noqa: E402
import water_path as wp  # noqa: E402

GOCCP = (0.497, 0.584)
ICOADS = (0.802, 0.819)
HADLEY = (6.236, 8.158)
LWP_BANDS = ("10S-10N", "15-35N", "15-35S", "45-65S", "global")
_OBS = None


def obs_lwp():
    global _OBS
    if _OBS is None:
        o = wp.obs(ROOT / "reference/raw/cloud_cci")
        import numpy as np
        ok = np.isfinite(o["lwp"])
        _OBS = {n: wp.band_mean(o["lat"][ok], o["lwp"][ok], lo, hi) * 1e3 for n, lo, hi in wp.BANDS}
    return _OBS


def score(path, lwp_json=None):
    with contextlib.redirect_stdout(io.StringIO()):
        r = rep.one(path, lwp_json)
        rows = p5_rows.rows(path)
    b, cz = r["bands"], r["ceres_bands"]
    import numpy as np
    area = {n: math.sin(math.radians(hi)) - math.sin(math.radians(lo))
            for n, lo, hi in rep.cre_bands.BANDS[:-1]}
    e3 = math.sqrt(sum(area[n] * (b[n]["clt"] - cz[n]["clt"]) ** 2 for n in area)
                   / sum(area.values()))
    o = obs_lwp()
    e4 = math.sqrt(np.mean([math.log(r["lwp"][n] / o[n]) ** 2 for n in LWP_BANDS]))
    wl = list(r["winter_low"].values())
    h = r["hadley"]
    zc = rows["metrics"]["zonal_precip_corr"]
    E = {
        "E1": r["band_error"] / 5.0,
        "E2": abs(r["trop_net_cre"] - cz["20°S–20°N"]["net"]) / 10.0,
        "E3": e3 / 0.08,
        "E4": e4 / math.log(2.0),
        "E5": (abs(wl[0] - GOCCP[0]) + abs(wl[1] - GOCCP[1])) / 2 / 0.10,
        "E6": (abs(r["rh_winter"][0] - ICOADS[0]) + abs(r["rh_winter"][1] - ICOADS[1])) / 2 / 0.05,
        "E7": (abs(h["pos_1e10_kg_s"] / HADLEY[0] - 1) + abs(h["neg_1e10_kg_s"] / HADLEY[1] - 1))
        / 2 / 0.25,
        "E8": max(0.0, 0.85 - zc) / 0.10,
    }
    J = sum(v * v for v in E.values())
    filt = {
        "crit12": bool(r["crit12"]), "cover": r["cover"] >= 0.51,
        "closure": (r["closure"] or 99) <= 0.5, "precip": 2.4 <= r["precip"] <= 3.4,
        "map_corr": r["precip_corr"] >= 0.694,
    }
    t21 = rows["truncation"] == 21
    counted = [ok for i, ok in enumerate(rows["pass"]) if not (t21 and i == len(rows["pass"]) - 1)]
    return {
        "truncation": rows["truncation"], "E": E, "J": J, "filters": filt,
        "eligible": all(filt.values()), "p5_pass": rows["pass"], "p5_value": rows["value"],
        "p5_count": int(sum(counted)), "p5_rows_counted": len(counted),
        "p4": {k: r[k] for k in ("albedo", "olr", "net_toa", "sw_cre", "lw_cre", "cover",
                                 "closure", "shape", "shape_notes")},
        "trop_net_cre": r["trop_net_cre"], "band_error": r["band_error"],
        "precip": r["precip"], "map_corr": r["precip_corr"], "zonal_corr": zc,
        "winter_low": wl, "rh_winter": list(r["rh_winter"]), "hadley": h, "lwp": r["lwp"],
        "zonal_clt": r["zonal_clt"], "lat": r["lat"], "bands": b, "ceres_bands": cz,
    }


def table(res, base):
    names = list(res)
    short = p5_rows.SHORT
    lines = ["| run | eligible (failed filters) | albedo / OLR / net TOA | SW / LW CRE | cover | "
             "trop. net CRE | band err | map / zonal P corr | P | E1 … E8 | J | P5 rows | lost vs base |",
             "|---" * 13 + "|"]
    for n in names:
        s = res[n]
        bad = [k for k, v in s["filters"].items() if not v]
        p4 = s["p4"]
        lost = [short[i] for i, (a, b) in enumerate(zip(res[base]["p5_pass"], s["p5_pass"]))
                if a and not b and not (s["truncation"] == 21 and i == len(short) - 1)]
        lines.append(
            f"| {n} | {'yes' if s['eligible'] else 'no (' + ', '.join(bad) + ')'} | "
            f"{p4['albedo']:.3f} / {p4['olr']:.1f} / {p4['net_toa']:+.2f} | "
            f"{p4['sw_cre']:.1f} / {p4['lw_cre']:.1f} | {p4['cover']:.3f} | "
            f"{s['trop_net_cre']:.1f} | {s['band_error']:.2f} | "
            f"{s['map_corr']:.3f} / {s['zonal_corr']:.3f} | {s['precip']:.2f} | "
            + " ".join(f"{v:.2f}" for v in s["E"].values())
            + f" | {s['J']:.2f} | {s['p5_count']} / {s['p5_rows_counted']} | "
            f"{', '.join(lost) if lost else '—'} |")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("runs", nargs="+", help="NAME=path")
    ap.add_argument("--base", required=True)
    ap.add_argument("--lwp-json", nargs="*", default=[],
                    help="NAME=size json (offline reconstruction for runs without cldwp)")
    ap.add_argument("--json")
    ap.add_argument("--md")
    a = ap.parse_args()
    lj = dict(s.split("=", 1) for s in a.lwp_json)
    res = {}
    for s in a.runs:
        name, path = s.split("=", 1)
        res[name] = score(path, lj.get(name))
        print(f"  scored {name}", file=sys.stderr)
    md = table(res, a.base)
    print(md)
    if a.md:
        pathlib.Path(a.md).write_text(md + "\n")
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(res, indent=1, default=float))


if __name__ == "__main__":
    main()
