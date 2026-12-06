#!/usr/bin/env python3
"""P5 step 3b (owner decision of 2026-12-03): size the snow cover scale S_c offline.

    .venv/bin/python -I tools/p5_snow_size.py out/<run> [--png fig] [--json f]

The run's monthly-mean snow mass (climatology `monthly_snw`) through the cover formula
f = S / (S + S_c), counted as the scorecard counts it (NH, Σ cell area · land · f), for S_c over
the range of the sources (8.8–31.8 kg m⁻², docs/tuning.md 2026-12-03) and a few values outside
it for reference, against the Rutgers NH extent per month. The P5 snow row is February within
±25 % of Rutgers (35–58 million km² at T42).
"""
import argparse
import json
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from scorecard import area_weights  # noqa: E402

MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
SC = [1.0, 3.0, 5.0, 8.8, 15.0, 20.0, 31.8]


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("--png")
    ap.add_argument("--json")
    a = ap.parse_args()
    run = ROOT / a.run
    meta = json.loads((run / "meta.json").read_text())
    lat = np.asarray(meta["grid"]["lat"])
    nlon = len(meta["grid"]["lon"])
    wts = area_weights(lat, nlon)
    ref = ROOT / "reference" / "derived" / f"t{meta['truncation']}"
    land = np.load(ref / "land.npy").astype(float)
    snc = np.nan_to_num(np.load(ref / "snc.npy").astype(float))
    snw = np.load(run / "climatology" / "monthly_snw.npy").astype(float)
    area = wts * 4 * np.pi * meta["planet"]["radius"] ** 2
    nh = (np.degrees(lat) > 0)[:, None]
    rut = [float(np.sum(area * snc[m] * nh) / 1e12) for m in range(12)]
    out = {"rutgers": rut, "model": {}}
    print("S_c   " + " ".join(f"{m:>5s}" for m in MON))
    print("Rutg  " + " ".join(f"{x:5.1f}" for x in rut))
    for s_c in SC:
        f = snw / (snw + s_c)
        ext = [float(np.sum(area * land * f[m] * nh) / 1e12) for m in range(12)]
        out["model"][str(s_c)] = ext
        print(f"{s_c:5.1f} " + " ".join(f"{x:5.1f}" for x in ext))
    # mass where Rutgers has cover
    fe = snc[1] >= 0.5
    sel = fe & (land >= 0.5) & nh
    w = area[sel]
    out["feb_share_S_lt_5_where_rutgers_ge_05"] = float(np.sum(w * (snw[1][sel] < 5)) / w.sum())
    out["feb_share_S_lt_15_where_rutgers_ge_05"] = float(np.sum(w * (snw[1][sel] < 15)) /
                                                         w.sum())
    print(f"Feb, land with Rutgers cover ≥ 0.5: share with S < 5 kg/m² "
          f"{out['feb_share_S_lt_5_where_rutgers_ge_05']:.2f}, S < 15 "
          f"{out['feb_share_S_lt_15_where_rutgers_ge_05']:.2f}")
    if a.png:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(figsize=(8, 5))
        x = np.arange(12)
        ax.plot(x, rut, "k-", lw=3, label="Rutgers")
        ax.fill_between([0.8, 1.2], [0.75 * rut[1]] * 2, [1.25 * rut[1]] * 2, color="0.8",
                        label="P5 row: Feb ±25 %")
        cm = plt.get_cmap("viridis")
        for i, s_c in enumerate(SC):
            inside = 8.8 <= s_c <= 31.8
            ax.plot(x, out["model"][str(s_c)], "-" if inside else ":", color=cm(i / len(SC)),
                    label=f"S_c {s_c:g}" + ("" if inside else " (outside the sources)"))
        ax.set_xticks(x)
        ax.set_xticklabels(MON)
        ax.set_ylabel("NH snow cover extent [million km²]")
        ax.set_title(f"Offline: model snow mass through f = S/(S+S_c), {a.run}")
        ax.legend(fontsize=7)
        fig.tight_layout()
        fig.savefig(ROOT / a.png, dpi=110)
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
