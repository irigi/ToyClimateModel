"""Fit the longwave ozone term `lw_ozone_tau` of the semi-gray scheme (owner decision of 2026-12-07,
ruling 3 on question 22): RRTMG with ozone against RRTMG without ozone, on Earth columns. Nothing
else is fitted; no CERES number, model climate or slab temperature enters.

    .rrtmg/bin/python -I tools/calibrate_lw_ozone.py out/p5/H/gates/gate_a \
        --rrtmg out/lwrefit/attrib/lw_columns.npz --knobs <calibration.json> --out <dir>

Columns: the 24 576 clear-sky columns of `tools/radiation_attrib.py lw` (T42 gate A, 24 snapshots of
years 2–6, every 8th longitude), rebuilt in the same order; their RRTMG OLR without ozone and with
climlab's APE ozone at each column's latitude come from that run's `lw_columns.npz` (the order is
checked by latitude). Target per column: ΔOLR_RRTMG = OLR(ozone) − OLR(no ozone). Model: the
scheme's ΔOLR between `lw_ozone_tau` = τ and 0, with the base longwave knobs of `--knobs` and the
Earth ozone placement of the shortwave (`ozone_p`, `ozone_width` = 1). τ minimises the
area-weighted mean square of the column residuals (one parameter).

Also reported: the clear-sky OLR of the base knobs with the fitted term against the gate's own scheme
(`olr_model` of the RRTMG file: the P3 knobs, no ozone term) and against RRTMG with ozone.
"""

import argparse
import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import radiation_attrib as ra  # noqa: E402


def columns(run, snapshots, stride):
    cols, lat = [], []
    for s in run.pick(snapshots):
        t, q, ps, ts = (run.f(n, s).astype(float) for n in ("t", "q", "ps", "ts"))
        for j in range(len(run.lat)):
            for i in range(0, len(run.lon), stride):
                cols.append({"ph": run.half * ps[j, i], "t": t[:, j, i], "q": np.maximum(q[:, j, i], 0.0),
                             "ts": ts[j, i], "lat": run.lat[j]})
                lat.append(run.lat[j])
    return cols, np.array(lat)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("--rrtmg", required=True)
    ap.add_argument("--knobs", required=True, help="calibration.json with the base longwave knobs")
    ap.add_argument("--out", required=True)
    ap.add_argument("--snapshots", type=int, default=24)
    ap.add_argument("--lon-stride", type=int, default=8)
    a = ap.parse_args()
    from scipy.optimize import minimize_scalar

    run = ra.Run(a.run)
    cols, lat = columns(run, a.snapshots, a.lon_stride)
    z = np.load(a.rrtmg)
    assert len(cols) == len(z["lat"]) and np.allclose(lat, z["lat"]), "column order differs from the RRTMG file"
    w = z["w"]
    target = z["olr_rrtmg_o3"] - z["olr_rrtmg"]
    cal = json.loads(pathlib.Path(a.knobs).read_text())
    lw = {k: v for k, v in cal["knobs"].items() if k.startswith("lw_")}
    oz_p = cal["earth_ozone"]["ozone_p"]

    base = np.array([r["olr"] for r in ra.toyclim(cols, lw)])
    cache = {}

    def model(tau):
        if tau not in cache:
            k = {**lw, "lw_ozone_tau": float(tau), "ozone_p": float(oz_p), "ozone_width": 1.0}
            cache[tau] = np.array([r["olr"] for r in ra.toyclim(cols, k)]) - base
        return cache[tau]

    def cost(tau):
        return float((((model(tau) - target) ** 2) * w).sum() / w.sum())

    s = minimize_scalar(cost, bounds=(0.0, 3.0), method="bounded", options={"xatol": 1e-5})
    tau = float(s.x)
    d = model(tau)
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    summ = {"lw_ozone_tau": tau, "ozone_p": oz_p, "ozone_width": 1.0, "rms_residual": float(np.sqrt(cost(tau))),
            "rrtmg_delta": ra.band_stats(target, lat, w), "scheme_delta": ra.band_stats(d, lat, w),
            "residual": ra.band_stats(d - target, lat, w), "knobs_from": a.knobs, "columns": len(cols),
            # clear-sky OLR of these base knobs with the fitted term, against the gate's scheme (P3 knobs, no
            # ozone term) and against RRTMG with ozone, on the same columns
            "olr_change_vs_p3_scheme": ra.band_stats(base + d - z["olr_model"], lat, w),
            "scheme_minus_rrtmg_o3": ra.band_stats(base + d - z["olr_rrtmg_o3"], lat, w),
            "base_minus_rrtmg_no_o3": ra.band_stats(base - z["olr_rrtmg"], lat, w)}
    np.savez(out / "lw_ozone_columns.npz", lat=lat, w=w, target=target, scheme=d, base=base)
    (out / "lw_ozone.json").write_text(json.dumps(summ, indent=1))
    lines = [f"lw_ozone_tau = {tau:.5f} (ozone_p {oz_p:.1f} Pa, width 1), rms column residual {summ['rms_residual']:.3f} W m⁻²",
             "| | global | " + " | ".join(n for n, _, _ in ra.BANDS) + " |", "|---|---|" + "---|" * len(ra.BANDS)]
    for k in ("rrtmg_delta", "scheme_delta", "residual", "olr_change_vs_p3_scheme", "scheme_minus_rrtmg_o3",
              "base_minus_rrtmg_no_o3"):
        lines.append(f"| {k} (band means) | {summ[k]['global']:+.2f} | "
                     + " | ".join(f"{summ[k][n]['mean']:+.2f}" for n, _, _ in ra.BANDS) + " |")
    (out / "lw_ozone.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
