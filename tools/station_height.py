#!/usr/bin/env python3
"""Question 197: the station comparison of the one height correction (a record, no pass rule).

Usage:
    python tools/station_height.py <run> --tables DIR [--json OUT]

Reads the P8 step 9 climate tables (`tools/step9_stations.py`, <out>/tables/<station>.csv: monthly tas of the
model at its own surface and of NOAA ISD 2011-2020) and, for the stations with a temperature record (at most two
months without observations), compares the annual mean of the monthly model − ISD biases:

- at the model's surface (no correction);
- at the station's height with the model's own Γ of each calendar month: t − Γ (z_station − z_model), Γ and z_model
  from `toyclim lapse` (the Rust code the viewer uses; bilinear at the run's station point with the weights of
  `stations.rs`), z_station the ISD elevation (`isd_elev_m`, docs/plans/p8_step9_isd.toml), through
  `step9_stations.height_terms` and `lapse_rate.t_at`, the functions that write the tables' height column;
- reported only, never used: a fixed 6.5 K/km, and the single Γ that best fits these stations (least squares of the
  annual bias b − Γ dz over the stations, dz = z_station − z_model).

Prints the per-station table and the summary (rms over all stations and over those with |dz| > 300 m, and the number
of stations whose |bias| falls with the model's Γ). The run and the tables are only read.
"""
import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):  # the machine is shared: at most 2 threads
    os.environ[_v] = str(min(2, int(os.environ.get(_v) or 2)))
import argparse
import csv
import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import isd_stations  # noqa: E402
import lapse_rate  # noqa: E402
import step9_stations  # noqa: E402


def read_table(path):
    rows = list(csv.DictReader(line for line in open(path) if not line.startswith("#")))
    f = lambda x: float(x) if x not in ("", None) else np.nan  # noqa: E731
    return (np.array([f(r["tas_C_model"]) for r in rows]), np.array([f(r["tas_C_obs"]) for r in rows]),
            np.array([f(r.get("tas_C_model_at_station_height")) for r in rows]))


def compare(run, tables, log=print):
    match = isd_stations.read_match()
    terms, note = step9_stations.height_terms(run, match, log)
    if not terms:
        raise SystemExit(f"no height correction for {run}: {note}")
    rows = []
    for s in match:
        f = pathlib.Path(tables) / f"{s['name']}.csv"
        if not f.exists() or s["name"] not in terms:
            continue
        tm, to, tcol = read_table(f)
        if np.isnan(to).sum() > 2:
            continue
        zs, zm, gam = terms[s["name"]]
        gam = np.array(gam)
        dz = zs - zm
        corr = lapse_rate.t_at(tm, zm, zs, gam)  # per calendar month
        rows.append({"name": s["name"], "z_station": zs, "z_model": zm, "dz": dz,
                     "gamma_mean_K_km": float(np.mean(gam) * 1e3),
                     "bias_none": float(np.nanmean(tm - to)), "bias_model": float(np.nanmean(corr - to)),
                     "bias_6p5": float(np.nanmean(tm - 6.5e-3 * dz - to)),
                     "table_column_max_diff": (float(np.nanmax(np.abs(np.round(corr, 2) - tcol)))
                                               if np.isfinite(tcol).any() else None)})
    dz = np.array([r["dz"] for r in rows])
    b = np.array([r["bias_none"] for r in rows])
    g_best = float(np.sum(b * dz) / np.sum(dz * dz))  # least squares of b - Γ dz
    for r in rows:
        r["bias_best"] = r["bias_none"] - g_best * r["dz"]
    hi = np.abs(dz) > 300

    def summ(key):
        a = np.array([r[key] for r in rows])
        return {"rms_K": float(np.sqrt(np.mean(a ** 2))), "rms_dz300_K": float(np.sqrt(np.mean(a[hi] ** 2))),
                "mean_abs_K": float(np.mean(np.abs(a))),
                "improved_vs_none": int(np.sum(np.abs(a) < np.abs(b)))}
    out = {"run": str(run), "tables": str(tables), "lapse": note, "stations": len(rows), "stations_dz300": int(hi.sum()),
           "best_single_gamma_K_km": g_best * 1e3,
           "summary": {"none": summ("bias_none"), "model_gamma": summ("bias_model"),
                       "fixed_6.5_reported_only": summ("bias_6p5"), "best_single_gamma_reported_only": summ("bias_best")},
           "rows": rows}
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("--tables", required=True)
    ap.add_argument("--json", default=None)
    a = ap.parse_args(argv)
    r = compare(a.run, a.tables)
    print(r["lapse"])
    print(f"{'station':14s} {'z_st':>6s} {'z_mod':>6s} {'dz':>6s} {'Γ K/km':>6s} {'none':>6s} {'model Γ':>7s} "
          f"{'6.5':>6s} {'best':>6s}")
    for x in sorted(r["rows"], key=lambda x: -abs(x["dz"])):
        print(f"{x['name']:14s} {x['z_station']:6.0f} {x['z_model']:6.0f} {x['dz']:6.0f} {x['gamma_mean_K_km']:6.2f} "
              f"{x['bias_none']:+6.2f} {x['bias_model']:+7.2f} {x['bias_6p5']:+6.2f} {x['bias_best']:+6.2f}")
    print(f"stations {r['stations']}, |dz| > 300 m: {r['stations_dz300']}; best single Γ "
          f"{r['best_single_gamma_K_km']:.2f} K/km (reported only)")
    for k, v in r["summary"].items():
        print(f"{k:32s} rms {v['rms_K']:.2f} K, |dz|>300 m rms {v['rms_dz300_K']:.2f} K, mean |bias| "
              f"{v['mean_abs_K']:.2f} K, improved {v['improved_vs_none']}")
    cols = [x["table_column_max_diff"] for x in r["rows"] if x["table_column_max_diff"] is not None]
    if cols:
        print(f"tables' height column against this recomputation: largest difference {max(cols):.3f} K")
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(r, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
