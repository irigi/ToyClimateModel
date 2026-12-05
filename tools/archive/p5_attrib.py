#!/usr/bin/env python3
"""P5 step 2a (owner decision of 2026-12-02): attribution of d7's shape pass, from the stage-C
output only (no new computation of clouds or radiation).

    .venv/bin/python -I tools/p5_attrib.py [--json out.json]

The d7 and d4 cloud sets (stage-C Latin-hypercube sets #51 and the best set of
r10_h07_t0_pt) on the four stage-B states with `ri_crit` 1 and `rh_ref` 0.7:
`bl_trigger_rh` {0, 0.85} × `deep_requires_pt` {false, true}. For each of the eight: the shape
test (`q13_cap_report.shape_test`) on the offline zonal cover, the latitude of the northern
40–70° maximum and its distance in rows from the poleward row, the offline hard filters
(criteria 1–2, cover ≥ 0.51, and the state's online closure, precipitation and map-correlation
filters) and J. Where the pair was also run online in stage D (d4, d6, d7), the online shape
test is given next to it.
"""
import argparse
import json
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from q13_cap_report import shape_test  # noqa: E402

STATES = [("r10_h07_t0_pf", 0, False), ("r10_h07_t0_pt", 0, True),
          ("r10_h07_t085_pf", 0.85, False), ("r10_h07_t085_pt", 0.85, True)]
ONLINE = {("r10_h07_t0_pt", "d4"): "d4", ("r10_h07_t0_pf", "d4"): "d6",
          ("r10_h07_t085_pt", "d7"): "d7"}


def north_max(lat, z):
    s = (lat >= 40) & (lat <= 70)
    ls, zs = lat[s], z[s]
    o = np.argsort(ls)
    ls, zs = ls[o], zs[o]
    k = int(np.argmax(zs))
    return float(ls[k]), int(len(ls) - 1 - k), float(zs[k])


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--json")
    a = ap.parse_args()
    C = ROOT / "out/p5/C"
    meta = json.loads((ROOT / "out/p5/A/a1/meta.json").read_text())
    lat = np.degrees(np.asarray(meta["grid"]["lat"]))
    ref = json.loads((C / "r10_h07_t0_pt.json").read_text())
    i_d4 = ref["best"]
    i_d7 = json.loads((C / "r10_h07_t085_pt.json").read_text())["best"]
    dscore = json.loads((ROOT / "out/p5/D/score.json").read_text())
    rows = []
    for st, trig, pt in STATES:
        js = json.loads((C / f"{st}.json").read_text())
        for tag, i in (("d7", i_d7), ("d4", i_d4)):
            e = js["sets"][i]
            z = np.asarray(e["zonal_cover"])
            ok, notes = shape_test(lat, z)
            nlat_, rows_in, zmax = north_max(lat, z)
            r = {"state": st, "trigger": trig, "deep_requires_pt": pt, "set": tag, "index": i,
                 "shape": bool(ok), "notes": notes, "n_max_lat": nlat_,
                 "n_max_rows_inside": rows_in, "eligible": e["eligible"],
                 "crit12": e["crit12"], "cover": e["cover"], "net_toa": e["net_toa"],
                 "albedo": e["albedo"], "J": e["J"], "trop_net_cre": e["trop_net_cre"]}
            on = ONLINE.get((st, tag))
            if on:
                key = [k for k in dscore if k.startswith(on + "_") or k == on][0]
                zo = np.asarray(dscore[key]["zonal_clt"])
                oko, noteso = shape_test(lat, zo)
                r["online"] = {"run": key, "shape": bool(oko), "notes": noteso,
                               "n_max_lat": north_max(lat, zo)[0], "J": dscore[key]["J"],
                               "eligible": dscore[key]["eligible"]}
            rows.append(r)
    print("state | set | shape (offline) | N max (rows inside) | eligible | J | online")
    for r in rows:
        on = r.get("online")
        ons = (f"{on['run']}: shape {'pass' if on['shape'] else 'fail'}, N max "
               f"{on['n_max_lat']:.1f}°, J {on['J']:.2f}") if on else "—"
        print(f"{r['state']} | {r['set']} | {'pass' if r['shape'] else 'fail'} | "
              f"{r['n_max_lat']:.1f}° ({r['n_max_rows_inside']}) | {r['eligible']} | "
              f"{r['J']:.2f} | {ons}")
        print("    " + " / ".join(r["notes"]))
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(rows, indent=1))


if __name__ == "__main__":
    main()
