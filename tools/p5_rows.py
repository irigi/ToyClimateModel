#!/usr/bin/env python3
"""P5 rows (SPEC.md §9.6 P5, `earth_amip` suite of tools/scorecard.py) for several runs, as a table.

    python tools/p5_rows.py NAME=out/<run> [NAME=out/<run> ...] [--json out.json] [--md out.md]

For each run: every P5 row, passed or failed, with the measured value (thresholds as in
tools/scorecard.py, unchanged). The cost row is only meaningful for a T42 run on 8 threads
on an idle machine; it is reported as measured from the run log, with the thread count noted.
"""
import argparse
import contextlib
import io
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import scorecard  # noqa: E402

SHORT = [
    "global P 2.4–3.4", "zonal P corr ≥ 0.85", "tropical peak 5–9", "subtropical minima < 2.5",
    "P map corr ≥ 0.60", "land T2m RMSE ≤ 4.5 K", "Jul−Jan T2m corr ≥ 0.90",
    "Jul−Jan amplitude 0.75–1.3", "SLP DJF/JJA corr ≥ 0.60", "jets 200 hPa 30–55 at 25–45°",
    "monsoon ≥ 3", "Köppen main ≥ 60 %", "named regions", "diurnal range", "NH snow Feb/Aug",
    "G ≤ 2.0", "energy closure ≤ 0.5", "water closure ≤ 1e-3", "cost ≤ 30 min/yr",
]


def values(r, m):
    """One short value string per row, in the order of SHORT."""
    rg = r["named_regions"]
    wrong = [k for k, v in rg.items() if v["model"] != v["expected"]]
    return [
        f"{r['global_precip_mm_day']:.2f}",
        f"{r['zonal_precip_corr']:.3f}",
        f"{r['tropical_peak']['mm_day']:.2f} at {r['tropical_peak']['lat']:.0f}°",
        f"{r['subtropical_min_NH_mm_day']:.2f} / {r['subtropical_min_SH_mm_day']:.2f}",
        f"{r['precip_map_corr']:.3f}",
        f"{r['land_tas_rmse_K']:.2f} (bias {r['land_tas_bias_K']:+.2f})",
        f"{r['land_tas_jul_jan_corr']:.3f}",
        f"{r['land_tas_jul_jan_amplitude_ratio']:.3f}",
        f"{r['psl_DJF_corr']:.3f} / {r['psl_JJA_corr']:.3f}",
        f"{r['jet200_NH_DJF']['u']:.1f} at {r['jet200_NH_DJF']['lat']:.0f}°, "
        f"{r['jet200_SH_JJA']['u']:.1f} at {r['jet200_SH_JJA']['lat']:.0f}°",
        f"{r['monsoon_jja_minus_djf_mm_day']:.2f}",
        f"{r['koppen_main_group_agreement']:.3f}",
        "all" if not wrong else "wrong: " + ", ".join(wrong),
        f"{r.get('diurnal_range_sahara_K', float('nan')):.1f} / "
        f"{r.get('diurnal_range_tropical_pacific_K', float('nan')):.2f}",
        f"{r['nh_snow_extent_Feb_Mkm2']:.1f} / {r['nh_snow_extent_Aug_Mkm2']:.1f}",
        f"{m.get('storm_index_G', float('nan')):.2f}",
        f"{m.get('energy_closure_atm_W_m2', float('nan')):.2f}",
        f"{m.get('water_closure_system_mm_day', float('nan')):.1e}",
        f"{r['cost_min_per_model_year']:.1f}" if "cost_min_per_model_year" in r else "—",
    ]


def rows(run):
    run = pathlib.Path(run)
    with contextlib.redirect_stdout(io.StringIO()):
        meta, c, info, diag = scorecard.load(run)
        m = scorecard.world_metrics(run, meta, c, info, diag)
        checks = scorecard.earth_amip(run, meta, c, info, diag, m)
    r = m["earth_amip"]
    return {"truncation": meta["truncation"], "pass": [bool(ok) for _, ok in checks],
            "value": values(r, m), "metrics": {k: v for k, v in r.items()
                                               if k not in ("zonal_precip_ref_mm_day",)},
            "G": m.get("storm_index_G"), "energy_closure": m.get("energy_closure_atm_W_m2"),
            "water_closure": m.get("water_closure_system_mm_day")}


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("runs", nargs="+", help="NAME=path")
    ap.add_argument("--json")
    ap.add_argument("--md")
    a = ap.parse_args()
    res = {}
    for s in a.runs:
        name, path = s.split("=", 1)
        res[name] = rows(path)
    names = list(res)
    lines = ["| P5 row | " + " | ".join(f"{n} (T{res[n]['truncation']})" for n in names) + " |",
             "|---|" + "---|" * len(names)]
    for i, row in enumerate(SHORT):
        cells = []
        for n in names:
            ok = res[n]["pass"][i]
            cells.append(f"{'✓' if ok else '**✗**'} {res[n]['value'][i]}")
        lines.append(f"| {row} | " + " | ".join(cells) + " |")
    lines.append("| rows passed | " + " | ".join(
        f"{sum(res[n]['pass'])} / {len(SHORT)}" for n in names) + " |")
    md = "\n".join(lines)
    print(md)
    if a.md:
        pathlib.Path(a.md).write_text(md + "\n")
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(res, indent=1, default=float))


if __name__ == "__main__":
    main()
